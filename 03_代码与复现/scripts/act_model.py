"""精简版 ACT (Action Chunking with Transformers) —— PJ7 用。

结构对齐原论文要点:
  1) 以「动作块」(chunk_len 步) 为预测单位, 而非单步;
  2) 图像 CNN + 本体状态 + latent token 送入 Transformer encoder;
  3) CVAE 风格训练: 训练时用真实动作块编码出 z, 推理时 z=0;
  4) Transformer decoder 以可学习 query 一次输出整块动作。

为在课程服务器上可复现且不依赖外网预训练权重, 视觉骨干用随机初始化的小 CNN
(不使用 ResNet18 预训练权重), 这一点会在报告中明确说明。
"""
import math
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F


class ACT(nn.Module):
    def __init__(self, state_dim, act_dim, chunk_len=32, hidden=256, nheads=8,
                 enc_layers=4, dec_layers=4, dim_ff=512, latent_dim=32,
                 dropout=0.1, img_channels=3):
        super().__init__()
        self.hidden = hidden
        self.chunk_len = chunk_len
        self.act_dim = act_dim
        self.latent_dim = latent_dim

        # --- 视觉骨干: 84x84 -> 6x6 tokens ---
        self.backbone = nn.Sequential(
            nn.Conv2d(img_channels, 64, 7, 2, padding=0), nn.ReLU(inplace=True),
            nn.Conv2d(64, 128, 5, 2, padding=0), nn.ReLU(inplace=True),
            nn.Conv2d(128, 256, 3, 2, padding=0), nn.ReLU(inplace=True),
            nn.Conv2d(256, 256, 3, 1, padding=0), nn.ReLU(inplace=True),
        )
        self.img_proj = nn.Linear(256, hidden)
        self.img_pos = nn.Parameter(torch.zeros(1, 64, hidden))

        self.state_proj = nn.Linear(state_dim, hidden)
        self.action_proj = nn.Linear(act_dim, hidden)
        self.latent_proj = nn.Linear(latent_dim, hidden)
        self.cls_emb = nn.Parameter(torch.zeros(1, 1, hidden))
        self.enc_pos = nn.Parameter(torch.zeros(1, 4, hidden))  # [z, state, img...] 用前 2 个 + 图像 token 的 img_pos
        self.query_emb = nn.Parameter(torch.zeros(1, chunk_len, hidden))
        self.cvae_pos = nn.Parameter(torch.zeros(1, chunk_len + 2, hidden))

        enc_layer = nn.TransformerEncoderLayer(hidden, nheads, dim_ff, dropout,
                                               activation="relu", batch_first=True,
                                               norm_first=True)
        self.encoder = nn.TransformerEncoder(enc_layer, enc_layers)
        cvae_layer = nn.TransformerEncoderLayer(hidden, nheads, dim_ff, dropout,
                                                activation="relu", batch_first=True,
                                                norm_first=True)
        self.cvae_encoder = nn.TransformerEncoder(cvae_layer, 2)
        dec_layer = nn.TransformerDecoderLayer(hidden, nheads, dim_ff, dropout,
                                               activation="relu", batch_first=True,
                                               norm_first=True)
        self.decoder = nn.TransformerDecoder(dec_layer, dec_layers)
        self.action_head = nn.Linear(hidden, act_dim)
        self.mu_head = nn.Linear(hidden, latent_dim)
        self.logvar_head = nn.Linear(hidden, latent_dim)

        self.apply(self._init_weights)
        nn.init.trunc_normal_(self.query_emb, std=0.02)
        nn.init.trunc_normal_(self.cls_emb, std=0.02)
        nn.init.trunc_normal_(self.img_pos, std=0.02)
        nn.init.trunc_normal_(self.enc_pos, std=0.02)
        nn.init.trunc_normal_(self.cvae_pos, std=0.02)

    @staticmethod
    def _init_weights(m):
        if isinstance(m, nn.Linear):
            nn.init.xavier_uniform_(m.weight)
            if m.bias is not None:
                nn.init.zeros_(m.bias)
        elif isinstance(m, nn.Conv2d):
            nn.init.kaiming_normal_(m.weight, mode="fan_out", nonlinearity="relu")
            if m.bias is not None:
                nn.init.zeros_(m.bias)

    def encode_cvae(self, state, actions):
        """训练时由 [cls, state, action_chunk] 推断 posterior z。"""
        B = state.shape[0]
        cls = self.cls_emb.expand(B, -1, -1)
        s = self.state_proj(state).unsqueeze(1)
        a = self.action_proj(actions)
        x = torch.cat([cls, s, a], dim=1)
        x = x + self.cvae_pos[:, : x.shape[1]]
        h = self.cvae_encoder(x)
        mu = self.mu_head(h[:, 0])
        logvar = self.logvar_head(h[:, 0]).clamp(-8.0, 8.0)
        return mu, logvar

    def forward(self, image, state, actions=None, kl_weight=1e-2, training=True):
        """image (B,3,H,W) float [0,1]; state (B,S); actions (B,K,A) 归一化后的真值(训练时)."""
        B = image.shape[0]
        mu = logvar = None
        if training:
            assert actions is not None
            mu, logvar = self.encode_cvae(state, actions)
            z = mu + torch.randn_like(mu) * torch.exp(0.5 * logvar)
        else:
            z = torch.zeros(B, self.latent_dim, device=image.device, dtype=image.dtype)

        f = self.backbone(image)                      # (B, 256, H', W')
        f = f.flatten(2).transpose(1, 2)              # (B, N, 256)
        img_tok = self.img_proj(f) + self.img_pos[:, : f.shape[1]]
        z_tok = self.latent_proj(z).unsqueeze(1) + self.enc_pos[:, :1]
        s_tok = self.state_proj(state).unsqueeze(1) + self.enc_pos[:, 1:2]
        mem = torch.cat([z_tok, s_tok, img_tok], dim=1)
        mem = self.encoder(mem)

        q = self.query_emb.expand(B, -1, -1)
        out = self.decoder(q, mem)
        pred = self.action_head(out)                  # (B, K, A)

        aux = {}
        if training:
            kl = -0.5 * torch.mean(1 + logvar - mu.pow(2) - logvar.exp())
            aux["kl"] = float(kl.detach().cpu())
            aux["kl_loss"] = kl_weight * kl
        return pred, aux

    @torch.no_grad()
    def predict(self, image, state, device):
        """image: (H,W,3) uint8, CHW 转换在推理侧完成, 与训练 sample_batch 一致。"""
        self.eval()
        chw = np.ascontiguousarray(np.asarray(image).transpose(2, 0, 1))
        img = torch.from_numpy(chw).float().div_(255.0).unsqueeze(0).to(device)
        st = torch.from_numpy(np.asarray(state, dtype=np.float32)).unsqueeze(0).to(device)
        pred, _ = self.forward(img, st, training=False)
        return pred[0].cpu().numpy()
