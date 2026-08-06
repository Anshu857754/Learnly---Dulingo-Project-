# Activation Functions

## Layman Explanation
An activation function decides how "excited" a neuron gets in response to its input, and crucially, it bends that response instead of leaving it a straight line. Without that bend, stacking layer after layer of a neural network would be mathematically no more powerful than a single layer — like stacking multiple rulers end to end and still only being able to draw straight lines. The bend is what lets networks learn curvy, complicated patterns.

## Technical Explanation
An activation function is applied element-wise to the output of a neuron's linear transformation (`w·x + b`) to introduce non-linearity into the network. Without any non-linear activation, a stack of any number of linear layers is mathematically equivalent to a single linear layer, since a composition of linear functions is itself linear — the network could never learn non-linear decision boundaries or represent complex functions, regardless of depth.

Common activation functions include: **sigmoid** (`1/(1+e^-x)`), which squashes outputs to (0, 1) and was historically popular for its probabilistic interpretation, but suffers from **vanishing gradients** for large-magnitude inputs, since its derivative approaches zero in both saturating tails; **tanh**, similar to sigmoid but zero-centered, mapping to (−1, 1); **ReLU** (Rectified Linear Unit, `max(0, x)`), which became the default for hidden layers in deep networks because it is cheap to compute and does not saturate for positive inputs, though it can suffer from "dying ReLU" (neurons stuck outputting zero for all inputs); and **softmax**, used at the output layer of multi-class classifiers to convert a vector of raw scores ("logits") into a probability distribution that sums to 1. Modern architectures, including transformers, often use smoother ReLU variants like GELU or SiLU/Swish, which tend to train slightly better in practice.

## Key Terms
- **Non-linearity**: a function that cannot be expressed as a linear combination of its inputs; essential for networks to model complex patterns.
- **Vanishing gradient**: when gradients become extremely small as they propagate backward, effectively halting learning in earlier layers.
- **ReLU**: `max(0, x)`, the most common hidden-layer activation in deep networks due to its simplicity and non-saturating positive region.
- **Softmax**: an activation that converts a vector of raw scores into a probability distribution over classes.
- **Logits**: the raw, un-normalized output scores of a model before an activation like softmax is applied.

## Common Misconceptions
- "Adding more linear layers always makes a network more powerful." Without non-linear activations between layers, any number of stacked linear layers collapses mathematically into a single linear transformation — depth without non-linearity adds no representational power.
- "ReLU has no downsides, so it should always be used everywhere." ReLU neurons can "die" (get stuck permanently outputting zero) if their input consistently ends up negative, which is why variants like Leaky ReLU or GELU are sometimes preferred.
- "Softmax and sigmoid are interchangeable for any output layer." Sigmoid is typically used for binary or independent multi-label outputs (each output between 0 and 1, not necessarily summing to 1), while softmax specifically produces a distribution over mutually exclusive classes that sums to exactly 1.
