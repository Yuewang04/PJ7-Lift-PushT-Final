"""Neural policy architectures (ACT / CoordConv-ACT / VisPushTNet) — zero external pretraining."""
from __future__ import annotations

from pathlib import Path
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F


class ACT(nn.Module):
    """Action Chunking with Transformers (CVAE + 4-layer Transformer Enc/Dec, random init)."""

    def __init__(
        self,
        state_dim: int,
        act_dim: int,
        chunk_len: int = 32,
        hidden: int = 256,
        nheads: int = 8,
        enc_layers: int = 4,
        dec_layers: int = 4,
        dim_ff: int = 512,
        latent_dim: int = 32,
        dropout: float = 0.1,
        img_channels: int = 3,
    ):
        super().__init__()
        self.hidden = hidden
        self.chunk_len = chunk_len
        self.act_dim = act_dim
        self.latent_dim = latent_dim

        # 84x84 -> 6x6 spatial feature grid (preserves sub-centimeter localization)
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
        self.enc_pos = nn.Parameter(torch.zeros(1, 4, hidden))
        self.query_emb = nn.Parameter(torch.zeros(1, chunk_len, hidden))
        self.cvae_pos = nn.Parameter(torch.zeros(1, chunk_len + 2, hidden))

        enc_layer = nn.TransformerEncoderLayer(hidden, nheads, dim_ff, dropout, activation="relu", batch_first=True, norm_first=True)
        self.encoder = nn.TransformerEncoder(enc_layer, enc_layers, enable_nested_tensor=False)
        cvae_layer = nn.TransformerEncoderLayer(hidden, nheads, dim_ff, dropout, activation="relu", batch_first=True, norm_first=True)
        self.cvae_encoder = nn.TransformerEncoder(cvae_layer, 2, enable_nested_tensor=False)
        dec_layer = nn.TransformerDecoderLayer(hidden, nheads, dim_ff, dropout, activation="relu", batch_first=True, norm_first=True)
        self.decoder = nn.TransformerDecoder(dec_layer, dec_layers)

        self.action_head = nn.Linear(hidden, act_dim)
        self.mu_head = nn.Linear(hidden, latent_dim)
        self.logvar_head = nn.Linear(hidden, latent_dim)

        self.apply(self._init_weights)
        for p in (self.query_emb, self.cls_emb, self.img_pos, self.enc_pos, self.cvae_pos):
            nn.init.trunc_normal_(p, std=0.02)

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
        B = state.shape[0]
        x = torch.cat([self.cls_emb.expand(B, -1, -1), self.state_proj(state).unsqueeze(1), self.action_proj(actions)], dim=1)
        h = self.cvae_encoder(x + self.cvae_pos[:, : x.shape[1]])
        return self.mu_head(h[:, 0]), self.logvar_head(h[:, 0]).clamp(-8.0, 8.0)

    def forward(self, image, state, actions=None, kl_weight: float = 1e-2, training: bool = True):
        B = image.shape[0]
        mu = logvar = None
        if training:
            assert actions is not None
            mu, logvar = self.encode_cvae(state, actions)
            z = mu + torch.randn_like(mu) * torch.exp(0.5 * logvar)
        else:
            z = torch.zeros(B, self.latent_dim, device=image.device, dtype=image.dtype)

        f = self.backbone(image).flatten(2).transpose(1, 2)
        img_tok = self.img_proj(f) + self.img_pos[:, : f.shape[1]]
        z_tok = self.latent_proj(z).unsqueeze(1) + self.enc_pos[:, :1]
        s_tok = self.state_proj(state).unsqueeze(1) + self.enc_pos[:, 1:2]
        mem = self.encoder(torch.cat([z_tok, s_tok, img_tok], dim=1))
        pred = self.action_head(self.decoder(self.query_emb.expand(B, -1, -1), mem))

        aux = {}
        if training:
            kl = -0.5 * torch.mean(1 + logvar - mu.pow(2) - logvar.exp())
            aux["kl"] = float(kl.detach().cpu())
            aux["kl_loss"] = kl_weight * kl
        return pred, aux


class SpatialSoftmax2D(nn.Module):
    def __init__(self, h: int = 21, w: int = 21, temp: float = 0.5):
        super().__init__()
        ys = torch.linspace(-1.0, 1.0, h)
        xs = torch.linspace(-1.0, 1.0, w)
        yy, xx = torch.meshgrid(ys, xs, indexing="ij")
        self.register_buffer("xx", xx.reshape(-1))
        self.register_buffer("yy", yy.reshape(-1))
        self.temp = temp

    def forward(self, feat):
        B, C, _, _ = feat.shape
        prob = F.softmax(feat.reshape(B, C, -1) / self.temp, dim=-1)
        return torch.cat([(prob * self.xx).sum(dim=-1), (prob * self.yy).sum(dim=-1)], dim=-1)


class VisPushTNet(nn.Module):
    """Zero-oracle CoordConv Spatial-Softmax alignment detector for PushT visual braking."""

    def __init__(self):
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv2d(8, 32, 3, stride=2, padding=1), nn.BatchNorm2d(32), nn.ReLU(),
            nn.Conv2d(32, 64, 3, stride=2, padding=1), nn.BatchNorm2d(64), nn.ReLU(),
            nn.Conv2d(64, 64, 3, stride=1, padding=1), nn.BatchNorm2d(64), nn.ReLU(),
        )
        self.ssm = SpatialSoftmax2D(21, 21, temp=0.5)
        self.head = nn.Sequential(
            nn.Linear(128 + 16, 128), nn.ReLU(),
            nn.Linear(128, 64), nn.ReLU(),
            nn.Linear(64, 5),
        )

    def forward(self, img8, st16):
        return self.head(torch.cat([self.ssm(self.conv(img8)), st16], dim=-1))


def load_act_checkpoint(path: str | Path, device: torch.device):
    ck = torch.load(str(path), map_location=device, weights_only=False)
    cfg = ck["config"]
    model = ACT(
        cfg["state_dim"],
        cfg["act_dim"],
        chunk_len=cfg["chunk_len"],
        img_channels=int(cfg.get("img_channels", 3)),
    ).to(device)
    model.load_state_dict(ck["model"])
    model.eval()
    norm = {k: np.asarray(v, dtype=np.float32) for k, v in ck["norm"].items()}
    return model, norm, cfg


def load_vis_pusht_net(path: str | Path, device: torch.device):
    ck = torch.load(str(path), map_location=device, weights_only=False)
    net = VisPushTNet().to(device)
    net.load_state_dict(ck["model"])
    net.eval()
    st_mean = np.asarray(ck["st_mean"], dtype=np.float32)
    st_std = np.asarray(ck["st_std"], dtype=np.float32)
    return net, st_mean, st_std
