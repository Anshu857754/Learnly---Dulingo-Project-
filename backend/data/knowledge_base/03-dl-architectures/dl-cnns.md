# Convolutional Neural Networks (CNNs)

## Layman Explanation
A CNN scans an image with a small sliding window, like sweeping a magnifying glass over a photo looking for the same simple pattern — an edge, a curve, a patch of color — everywhere it appears. Early layers spot simple shapes like edges, and later layers combine those into bigger concepts like "eye," "wheel," or "cat," the same way you'd recognize a face by first noticing eyes and a mouth, then realizing they add up to a face.

## Technical Explanation
A Convolutional Neural Network (CNN) is a neural network architecture specialized for grid-structured data, most commonly images. Its core building block is the **convolutional layer**, which slides a small learnable **filter** (or kernel, e.g., 3×3 pixels) across the input, computing a dot product at each position to produce a **feature map**. Because the same filter's weights are reused at every spatial position (**parameter sharing**), CNNs are far more parameter-efficient than a fully-connected layer would be for image-sized inputs, and they naturally encode **translation invariance** — a pattern the filter detects is recognized regardless of where it appears in the image.

CNNs are typically built as a stack of convolutional layers (each followed by a non-linear activation) interleaved with **pooling layers** (e.g., max pooling), which downsample feature maps by keeping only the strongest activation in each local region, reducing spatial resolution and computation while adding a degree of positional robustness. Stacking many such layers creates a hierarchy: early layers learn low-level features (edges, colors, textures), middle layers combine these into parts (shapes, textures patterns), and deep layers combine parts into whole-object representations — a property known as **hierarchical feature learning**, which emerges automatically from training rather than being hand-designed. CNNs dominated computer vision for roughly a decade and remain widely used, though vision transformers have become competitive for many large-scale image tasks in recent years.

## Key Terms
- **Convolutional layer**: a layer that slides a small learnable filter across an input, computing local dot products to produce a feature map.
- **Filter / kernel**: the small grid of learnable weights that a convolutional layer slides across its input.
- **Parameter sharing**: reusing the same filter weights at every spatial position, drastically reducing parameter count versus a fully-connected layer.
- **Pooling**: downsampling a feature map by aggregating (e.g., taking the max) over local regions.
- **Receptive field**: the region of the original input that influences a given neuron's activation, which grows larger in deeper layers.

## Common Misconceptions
- "A CNN's filters are hand-designed by engineers to detect specific features like edges." The filter weights are learned automatically from data via backpropagation, just like any other neural network parameter — engineers choose the architecture (filter sizes, layer counts), not what pattern each filter detects.
- "CNNs can only be used for images." CNNs are broadly applicable to any grid-like or locally-correlated data, including audio spectrograms, time series, and even some text applications, though transformers now dominate most text tasks.
- "Bigger filters (e.g., 11x11) are generally better than small ones (e.g., 3x3)." Modern CNN designs favor stacking multiple small filters (like several 3x3 layers), which can achieve an equivalent receptive field with fewer parameters and more non-linearity than one large filter.
