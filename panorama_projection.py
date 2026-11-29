"""Equirectangular panorama to perspective conversion."""
import numpy as np
from PIL import Image


def perspective(image, width, height, yaw=0, pitch=0, fov=85):
    width, height = int(width), int(height)
    if width < 1 or height < 1 or width * height > 12_000_000:
        raise ValueError("Invalid output size")
    half = np.tan(np.deg2rad(np.clip(fov, 25, 120)) / 2)
    xx = np.linspace(-half, half, width, dtype=np.float32)
    yy = np.linspace(half * height / width, -half * height / width, height, dtype=np.float32)
    x, y = np.meshgrid(xx, yy)
    z = np.ones_like(x)
    norm = np.sqrt(x*x + y*y + z*z)
    x /= norm; y /= norm; z /= norm
    angle = np.deg2rad(pitch)
    yp = y * np.cos(angle) + z * np.sin(angle)
    zp = z * np.cos(angle) - y * np.sin(angle)
    lon = np.arctan2(x, zp) + np.deg2rad(yaw)
    lat = np.arcsin(np.clip(yp, -1, 1))
    source = np.asarray(image.convert("RGB"))
    sh, sw = source.shape[:2]
    u = ((lon/(2*np.pi) + .5)*sw) % sw
    v = np.clip((.5-lat/np.pi)*(sh-1), 0, sh-1)
    x0 = np.floor(u).astype(np.int32); y0 = np.floor(v).astype(np.int32)
    x1 = (x0+1)%sw; y1 = np.minimum(y0+1, sh-1)
    dx = (u-x0)[...,None]; dy = (v-y0)[...,None]
    top = source[y0,x0]*(1-dx) + source[y0,x1]*dx
    bottom = source[y1,x0]*(1-dx) + source[y1,x1]*dx
    return Image.fromarray((top*(1-dy)+bottom*dy).astype(np.uint8), "RGB")
