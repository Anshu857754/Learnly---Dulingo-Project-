# Loss Functions and Gradient Descent

## Layman Explanation
A loss function is a score that tells the model "how wrong" its guess was — lower is better, like golf. Gradient descent is the strategy for improving that score: imagine standing on a foggy hillside trying to reach the lowest point in the valley by feeling which direction slopes downward under your feet and taking a small step that way, then repeating. Do that enough times and you end up near the bottom.

## Technical Explanation
A **loss function** (or cost function) quantifies the discrepancy between a model's predictions and the true targets as a single number to be minimized. Common choices include **mean squared error** for regression and **cross-entropy loss** for classification. Training a model means searching for the parameter values that minimize the average loss over the training set.

**Gradient descent** is the standard algorithm for that search. It computes the **gradient** — the vector of partial derivatives of the loss with respect to each parameter, which points in the direction of steepest increase — and updates each parameter by taking a small step in the *opposite* direction, scaled by a **learning rate**: `θ ← θ − η · ∇L(θ)`. Repeating this update over many iterations gradually moves parameters toward a region of low loss. A learning rate that is too large can overshoot minima and diverge; one that is too small makes training impractically slow.

In practice, computing the exact gradient over an entire dataset every step is expensive, so **stochastic gradient descent (SGD)** and its mini-batch variant estimate the gradient using a small random subset (a batch) of examples at each step. This introduces noise into the updates but makes each step far cheaper and, empirically, often helps the optimizer escape shallow local minima. Modern training almost always uses adaptive-learning-rate variants of SGD, such as Adam, which adjust the effective step size per parameter based on the history of past gradients.

## Key Terms
- **Loss function**: a scalar measure of how far a model's predictions are from the true targets.
- **Gradient**: the vector of partial derivatives of the loss with respect to each parameter, pointing toward steepest increase.
- **Learning rate**: a scalar controlling how large a step is taken during each parameter update.
- **Stochastic gradient descent (SGD)**: gradient descent using a small random batch of data per update instead of the full dataset.
- **Epoch**: one full pass through the entire training dataset during training.

## Common Misconceptions
- "Gradient descent always finds the global minimum of the loss." In the high-dimensional, non-convex loss landscapes typical of neural networks, it generally converges to some good local minimum or saddle-region, not a provably global one — and in practice this still works well.
- "A smaller learning rate is always safer and better." Too small a learning rate can make training so slow it effectively never converges in a reasonable time, or gets stuck in poor local regions; the learning rate is a trade-off, not a dial to always minimize.
- "The gradient tells you the size of the step to take." The gradient only gives a direction (of steepest increase); the actual step size is separately controlled by the learning rate.
