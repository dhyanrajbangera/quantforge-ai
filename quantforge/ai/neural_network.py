"""Optional compact PyTorch network for supervised research experiments."""


def build_mlp(input_features: int, hidden_units: int = 32, output_units: int = 1):
    """Create an MLP; caller controls chronological splitting and training procedure."""
    if min(input_features,hidden_units,output_units)<=0:
        raise ValueError("network dimensions must be positive")
    try:
        import torch.nn as nn
    except ImportError as exc:
        raise RuntimeError("install quantforge-ai[ml] to use the PyTorch network") from exc
    return nn.Sequential(nn.Linear(input_features,hidden_units),nn.ReLU(),
                         nn.Linear(hidden_units,hidden_units),nn.ReLU(),nn.Linear(hidden_units,output_units))
