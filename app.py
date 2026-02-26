from pywps import Service
from processes.inpainting_process import InpaintingProcess

processes = [InpaintingProcess()]
application = Service(processes)
