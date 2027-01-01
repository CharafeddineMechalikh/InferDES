from types import SimpleNamespace as NS
__version__ = "fake"
version = NS(cuda="12.4")
cuda = NS(synchronize=lambda: None, empty_cache=lambda: None)
backends = NS(cudnn=NS(version=lambda: 0))
