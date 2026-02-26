import torch
import os

from PIL import Image
from diffusers import StableDiffusionInpaintPipeline

MODEL_PATH = os.environ.get("SD_INPAINT_MODEL_PATH", "/models/stable-diffusion-inpainting")

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
DTYPE = torch.float16 if DEVICE == "cuda" else torch.float32

pipe = StableDiffusionInpaintPipeline.from_pretrained(
    MODEL_PATH,
    torch_dtype=DTYPE,
)

pipe = pipe.to(DEVICE)


def run_inpainting(image_path, mask_path, prompt, output_path):
    image = Image.open(image_path).convert("RGB")
    mask_image = Image.open(mask_path).convert("RGB")

    # (Optional but recommended) disable autograd for inference
    with torch.inference_mode():
        result = pipe(
            prompt=prompt,
            image=image,
            mask_image=mask_image
        ).images[0]

    result.save(output_path, format="PNG")
    return output_path
