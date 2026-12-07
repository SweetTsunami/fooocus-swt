import os
from collections import OrderedDict

import modules.core as core
import torch
from ldm_patched.contrib.external_upscale_model import ImageUpscaleWithModel
from ldm_patched.pfn.architecture.RRDB import RRDBNet as ESRGAN
from modules.config import downloading_upscale_model

opImageUpscaleWithModel = ImageUpscaleWithModel()


def load_generic_upscaler(model_filename):
    import ldm_patched.modules.utils
    from ldm_patched.pfn import model_loading
    print(f'[SWT Upscaler] Loading {model_filename}')
    sd = ldm_patched.modules.utils.load_torch_file(model_filename, safe_load=True)
    if "module.layers.0.residual_group.blocks.0.norm1.weight" in sd:
        sd = ldm_patched.modules.utils.state_dict_prefix_replace(sd, {"module.": ""})
    return model_loading.load_state_dict(sd)


model = None


def perform_upscale(img):
    global model

    print(f'Upscaling image with shape {str(img.shape)} ...')

    if model is None:
        model_filename = downloading_upscale_model()
        if os.path.basename(model_filename) != 'fooocus_upscaler_s409985e5.bin':
            # fooocus-swt: swt_upscale_model, loaded the way ComfyUI's UpscaleModelLoader does
            model = load_generic_upscaler(model_filename)
        else:
            sd = torch.load(model_filename, weights_only=True)
            sdo = OrderedDict()
            for k, v in sd.items():
                sdo[k.replace('residual_block_', 'RDB')] = v
            del sd
            model = ESRGAN(sdo)
        model.cpu()
        model.eval()

    img = core.numpy_to_pytorch(img)
    img = opImageUpscaleWithModel.upscale(model, img)[0]
    img = core.pytorch_to_numpy(img)[0]

    return img
