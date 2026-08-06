# Backpropagation

## Layman Explanation
If a neural network makes a mistake, backpropagation is how it figures out which of its many internal knobs to blame, and by how much, so it can nudge each one in the right direction. It's like tracing a customer complaint backward through a factory assembly line — step by step, back from the finished product to each station — to figure out exactly which machine's settings need adjusting and by how much.

## Technical Explanation
Backpropagation is the algorithm that efficiently computes the gradient of the loss function with respect to every parameter in a neural network, making gradient-descent training of deep, multi-layer networks computationally feasible. It relies on the **chain rule** of calculus: since a neural network is a composition of functions (layer after layer), the derivative of the loss with respect to an early-layer parameter can be computed by multiplying together the derivatives of each layer it passes through on the way to the output.

Concretely, training proceeds in two passes. The **forward pass** feeds an input through the network layer by layer, computing and caching each layer's output, ultimately producing a prediction and a loss value. The **backward pass** then starts at the loss and moves backward through the network, applying the chain rule at each layer to compute the gradient of the loss with respect to that layer's parameters and inputs, reusing the intermediate values cached during the forward pass. This backward computation is dramatically more efficient than naively perturbing each parameter individually to estimate its gradient, since it computes gradients for all parameters in roughly the same cost as one extra forward pass, rather than one pass per parameter. Once every parameter's gradient is known, an optimizer (e.g., SGD or Adam) uses them to update the weights. Modern deep learning frameworks (PyTorch, TensorFlow/JAX) implement backpropagation automatically via **automatic differentiation**, so engineers rarely hand-derive these gradients themselves.

## Key Terms
- **Chain rule**: the calculus rule for differentiating a composition of functions, applied layer-by-layer in backpropagation.
- **Forward pass**: computing a network's output (and loss) by running an input through the layers in order.
- **Backward pass**: propagating the loss's gradient backward through the network to compute each parameter's gradient.
- **Automatic differentiation**: a framework capability that automatically computes exact gradients of any computation graph, underlying backpropagation in practice.
- **Computation graph**: the graph of operations tracking how inputs flow through a model to produce an output, used to apply the chain rule during backpropagation.

## Common Misconceptions
- "Backpropagation is a different learning algorithm from gradient descent." Backpropagation is not an alternative to gradient descent — it's the efficient method for computing the gradients that gradient descent then uses to update parameters.
- "Backpropagation requires re-running the forward pass separately for every single parameter." Backpropagation reuses the single forward pass's cached intermediate values and computes all parameters' gradients together in one backward pass, which is precisely what makes it efficient.
- "Backpropagation guarantees the loss decreases every single step." It computes an accurate gradient direction, but factors like too-large a learning rate or noisy mini-batches can still cause the loss to increase on an individual step even with correct gradients.
