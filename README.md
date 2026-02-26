# Inpainting WPS

OGC WPS service that runs Stable Diffusion inpainting on GeoTIFF inputs. It converts GeoTIFF to PNG, performs inpainting, then converts the result back to GeoTIFF and returns it inline.

## Features
- WPS `inpainting` process with GeoTIFF input/output
- Inline GeoTIFF response (no external URL required)
- Single inpainting run at a time with automatic queuing
- Optional CUDA support

## Requirements
- Python 3.10+ recommended
- A Stable Diffusion inpainting model available locally
- GPU support is recommended for performance. If you run in Docker with GPU support, you must install the NVIDIA Container Toolkit on the host.

## How To Run (Docker Example)
to create the docker image, navigate to the project folder and run: 
```bash
docker build -t inpainting_wps .
```

```bash
docker run --rm -p 8000:8000 \
  --gpus all \
  -v <path to your model here>:/models/stable-diffusion-inpainting:ro \
  -e SD_INPAINT_MODEL_PATH=/models/stable-diffusion-inpainting \
  inpainting_wps
```

## Process Documentation

### Identifier
`inpainting`

### Inputs
- `image` (ComplexInput, GeoTIFF): Input image
- `mask` (ComplexInput, GeoTIFF): Mask image
- `prompt` (LiteralInput, string): Inpainting prompt

### Output
- `result` (ComplexOutput, GeoTIFF): Inpainted GeoTIFF returned inline

### Notes
- Only one inpainting process runs at a time. Additional requests wait until the current run finishes.
- Temporary files are created per request and removed automatically.

## Example WPS Execute (XML)
Below is a minimal WPS `Execute` request using inline data. Replace the GeoTIFF paths with your own files and base64-encode them if your WPS client requires it.

```xml
<wps:Execute service="WPS" version="1.0.0"
  xmlns:wps="http://www.opengis.net/wps/1.0.0"
  xmlns:ows="http://www.opengis.net/ows/1.1"
  xmlns:xlink="http://www.w3.org/1999/xlink"
  xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <ows:Identifier>inpainting</ows:Identifier>
  <wps:DataInputs>
    <wps:Input>
      <ows:Identifier>image</ows:Identifier>
      <wps:Data>
        <wps:ComplexData mimeType="image/tiff">...GeoTIFF bytes...</wps:ComplexData>
      </wps:Data>
    </wps:Input>
    <wps:Input>
      <ows:Identifier>mask</ows:Identifier>
      <wps:Data>
        <wps:ComplexData mimeType="image/tiff">...GeoTIFF bytes...</wps:ComplexData>
      </wps:Data>
    </wps:Input>
    <wps:Input>
      <ows:Identifier>prompt</ows:Identifier>
      <wps:Data>
        <wps:LiteralData>a roundabout</wps:LiteralData>
      </wps:Data>
    </wps:Input>
  </wps:DataInputs>
  <wps:ResponseForm>
    <wps:RawDataOutput mimeType="image/tiff">
      <ows:Identifier>result</ows:Identifier>
    </wps:RawDataOutput>
  </wps:ResponseForm>
</wps:Execute>
```

## Project Structure
- `app.py` WPS service entry point
- `processes/inpainting_process.py` WPS process implementation
- `inpainting_model.py` Stable Diffusion inpainting wrapper
