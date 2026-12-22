# Attention

Scaled dot-product attention, then twelve heads side by side. Every number on screen comes from the small, untrained, deterministic model in `model.py`: the scores, the causal mask, the row-wise softmax and the weighted sum. It illustrates the operation and says nothing about what a trained head learns.

```sh
PY=~/.manim-agent/render/.venv/bin/python
$PY examples/attention/check_numerics.py
$PY -m manim render -ql --config_file examples/attention/manim.cfg --media_dir /tmp/attention examples/attention/attention.py ScaledDotProductAttention MultiHeadedAttention
```

Adapted from [the CE attention scenes](https://github.com/adithya-s-k/manim_skill/blob/cef045011722d285692e3381d12d4d637da56e18/skills/manimce-best-practices/examples/attention/scenes.py) in `manim_skill`, under the MIT license in `LICENSE.upstream`. The layout and sequence are adapted. The model and its checks are new. The mathematics follows sections 3.2.1 and 3.2.2 of [Attention Is All You Need](https://arxiv.org/abs/1706.03762).
