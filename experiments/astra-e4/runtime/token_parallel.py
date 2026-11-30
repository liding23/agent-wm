"""Distribute only token-independent Cosmos MLP work; keep attention intact."""
import copy
import torch


def install(network):
    groups = torch.cuda.device_count()
    assert groups in (2, 4)
    blocks = [m for m in network.modules() if type(m).__name__ == 'GPT2FeedForward']
    if not blocks:
        raise RuntimeError('Expected Cosmos GPT2FeedForward blocks')
    counts = [0] * groups

    def wrap(block):
        original = block.forward
        peers = [copy.deepcopy(block).eval().to(device=f'cuda:{i}') for i in range(1, groups)]
        def forward(x):
            tokens = x.reshape(-1, x.shape[-1])
            parts = tokens.tensor_split(groups, dim=0)
            # No operation in this MLP mixes tokens. All devices retain token order.
            shards = []
            for i, (fn, part) in enumerate(zip([original, *peers], parts)):
                with torch.cuda.device(i):
                    shards.append(fn(part.to(f'cuda:{i}', non_blocking=True)))
                counts[i] += part.shape[0]
            return torch.cat([s.to(x.device, non_blocking=True) for s in shards]).reshape(x.shape)
        block.forward = forward
    for block in blocks:
        wrap(block)
    return counts
