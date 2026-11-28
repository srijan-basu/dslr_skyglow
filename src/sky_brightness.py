#Calculates the skybrightness of the central patch of 800*800 binned pixels
import numpy as np
from src.photometry_tools import clipped_median

def skyglow(frame, exp, zp, pixel_scale, crop_half=400):
    cx, cy = frame.shape[0]//2, frame.shape[1]//2
    patch = frame[cx-crop_half:cx+crop_half, cy-crop_half:cy+crop_half]
    adu, _, _ = clipped_median(patch)
    if not np.isfinite(adu) or adu<= 0:
        raise ValueError(f"Sky ADU level must be positive, got {adu}. Check dark/flat calibration.")
    print(adu)
    mag = float(zp-2.5*np.log10(adu/exp)+5*np.log10(pixel_scale))
    return mag

