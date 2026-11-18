#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shared v3.38 PCD pose network architecture (train + inference identical).

Input : 96x96 RGB uint8 frame, scaled to [0,1].
Output: 4 floats = (px/512, py/512, sin(theta), cos(theta)), where
        (px,py) is gym_pusht's block.position (CoG, world 512 scale) and
        theta is block.angle in radians.  sin/cos avoid wrap discontinuities.

No privileged input at inference.  The network is trained ONLY on synthetic
single-frame renders whose labels come from env.unwrapped.block (offline).
"""
import torch
import torch.nn as nn


class PCDNet(nn.Module):
    def __init__(self):
        super().__init__()
        self.f = nn.Sequential(
            nn.Conv2d(3, 16, 3, padding=1), nn.ReLU(inplace=True),
            nn.MaxPool2d(2),                       # 48x48
            nn.Conv2d(16, 32, 3, padding=1), nn.ReLU(inplace=True),
            nn.MaxPool2d(2),                       # 24x24
            nn.Conv2d(32, 64, 3, padding=1), nn.ReLU(inplace=True),
            nn.MaxPool2d(2),                       # 12x12
            nn.Flatten(),
            nn.Linear(64 * 12 * 12, 128), nn.ReLU(inplace=True),
            nn.Linear(128, 4),
        )

    def forward(self, x):
        return self.f(x)


def predict_pose(net, im, numpy):
    """Return (pc_xy world-px, theta radians) for one uint8 HWC frame."""
    import torch
    x = torch.from_numpy(numpy.ascontiguousarray(im, dtype=numpy.uint8))
    x = x.permute(2, 0, 1).float().div_(255.0).unsqueeze(0)
    with torch.no_grad():
        y = net(x).cpu().numpy()[0]
    pc = numpy.asarray([float(y[0]) * 512.0, float(y[1]) * 512.0],
                       dtype=numpy.float64)
    th = float(numpy.arctan2(float(y[2]), float(y[3])))
    return pc, th
