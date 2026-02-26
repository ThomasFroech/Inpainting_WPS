from pywps import Process, LiteralInput, ComplexInput, ComplexOutput, FORMATS
from pywps.response.execute import ExecuteResponse

import rasterio
from rasterio.transform import from_origin
from PIL import Image
import numpy as np
import os
import tempfile
from filelock import FileLock
#import multiprocessing
#multiprocessing.set_start_method('spawn', force=True)




def geotiff_to_png(tiff_path, png_path):
    """Convert GeoTIFF → PNG."""
    with rasterio.open(tiff_path) as src:
        img = src.read()  # shape: (bands, H, W)

        # If it's multi-band (e.g., RGB or RGBA), transpose for PIL
        if img.shape[0] in (3, 4):
            img = np.transpose(img, (1, 2, 0))
        else:
            # for 1-band images → convert to grayscale
            img = img[0]

        im = Image.fromarray(img)
        im.save(png_path)


def png_to_geotiff(png_path, tiff_path, reference_tif=None):
    """Convert PNG → GeoTIFF.

    If reference_tif is provided, copy its CRS & transform.
    Otherwise, output non-georeferenced GeoTIFF.
    """
    im = Image.open(png_path)
    arr = np.array(im)

    # Ensure 3D array (bands, H, W)
    if arr.ndim == 2:
        arr = arr[np.newaxis, ...]  # one band
    else:
        arr = np.transpose(arr, (2, 0, 1))  # HWC → CHW

    height, width = arr.shape[1], arr.shape[2]

    # Default transform (pixel grid)
    transform = from_origin(0, 0, 1, 1)
    crs = None

    # Copy geospatial metadata from input if available
    if reference_tif:
        with rasterio.open(reference_tif) as ref:
            transform = ref.transform
            crs = ref.crs

    profile = {
        "driver": "GTiff",
        "height": height,
        "width": width,
        "count": arr.shape[0],
        "dtype": arr.dtype,
        "transform": transform,
        "crs": crs
    }

    with rasterio.open(tiff_path, "w", **profile) as dst:
        dst.write(arr)


class InpaintingProcess(Process):
    def __init__(self):
        inputs = [
            ComplexInput('image', 'Input Image', supported_formats=[FORMATS.GEOTIFF]),
            ComplexInput('mask', 'Mask Image', supported_formats=[FORMATS.GEOTIFF]),
            LiteralInput('prompt', 'Prompt', data_type='string')
        ]

        outputs = [
            # Return inline (embedded) data instead of a server-side reference URL
            ComplexOutput('result', 'Inpainted Result', supported_formats=[FORMATS.GEOTIFF], as_reference=False)
        ]

        super().__init__(
            self._handler,
            identifier='inpainting',
            title='Stable Diffusion Inpainting',
            abstract='Runs local SD inpainting model via OGC WPS with automatic PNG conversion.',
            inputs=inputs,
            outputs=outputs,
            store_supported=True,
            status_supported=True,
        )

    def _handler(self, request, response):
        from inpainting_model import run_inpainting
        img_path = request.inputs['image'][0].file
        mask_path = request.inputs['mask'][0].file
        prompt = request.inputs['prompt'][0].data


        # some checks
        print("img_path:", img_path)
        print("exists:", os.path.exists(img_path))
        print("size:", os.path.getsize(img_path))
        print("mask_path:", mask_path)
        print("exists:", os.path.exists(mask_path))
        print("size:", os.path.getsize(mask_path))

        lock_path = os.environ.get("INPAINT_LOCK_PATH", "/tmp/inpainting_wps.lock")
        lock = FileLock(lock_path)

        # Ensure only one inpainting runs at a time, but allow sequential requests.
        with lock:
            with tempfile.TemporaryDirectory(prefix="inpaint_") as tmpdir:
                # Temporary paths for PNGs
                img_png = os.path.join(tmpdir, "image.png")
                mask_png = os.path.join(tmpdir, "mask.png")
                output_png = os.path.join(tmpdir, "output.png")
                output_tiff = os.path.join(tmpdir, "result.tif")

                # Convert GeoTIFF → PNG
                geotiff_to_png(img_path, img_png)
                geotiff_to_png(mask_path, mask_png)

                # Run model using PNG
                run_inpainting(img_png, mask_png, prompt, output_path=output_png)

                # Convert result PNG → GeoTIFF
                png_to_geotiff(output_png, output_tiff, reference_tif=img_path)

                # Send the GeoTIFF back *inline* (similar “direct transfer” to uploads),
                # instead of returning a reference that needs the container to expose a URL.
                response.outputs["result"].output_format = FORMATS.GEOTIFF
                with open(output_tiff, "rb") as f:
                    response.outputs["result"].data = f.read()

        return response
