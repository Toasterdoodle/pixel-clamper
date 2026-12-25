"""Pixelated Abstraction, Timothy Gerstner (2013), chapter 4.

https://cragl.cs.gmu.edu/pixelate/gerstner_thesis.pdf
The optimizer works on a grid of superpixels. Its palette and the boundaries
of those regions influence one another at every temperature.
"""
import numpy as np
from PIL import Image


# Linear sRGB to XYZ, normalized by the D65 white point.
XYZ = np.array([[.4124564, .3575761, .1804375],
                [.2126729, .7151522, .0721750],
                [.0193339, .1191920, .9503041]]) / np.array([.95047, 1., 1.08883])[:, None]
DELTA = 6 / 29


def to_lab(rgb):
    s = np.arange(256, dtype=np.float32) / 255
    linear = np.where(s <= .04045, s / 12.92, ((s + .055) / 1.055) ** 2.4)
    xyz = linear[rgb] @ XYZ.astype(np.float32).T
    x, y, z = np.where(xyz > DELTA**3, np.cbrt(xyz),
                       xyz / (3 * DELTA**2) + 4/29).T
    return np.column_stack((116*y - 16, 500*(x-y), 200*(y-z)))


def to_rgb(lab, saturation):
    light, a, b = lab.T
    y = (light + 16) / 116
    f = np.column_stack((y + saturation*a/500, y, y - saturation*b/200))
    xyz = np.where(f > DELTA, f**3, 3*DELTA**2 * (f - 4/29))
    linear = np.clip(xyz @ np.linalg.inv(XYZ).T, 0, 1)
    srgb = np.where(linear <= .0031308, linear*12.92, 1.055*linear**(1/2.4) - .055)
    return np.rint(255 * srgb).astype(np.uint8)


def smooth(grid, bilateral=False):
    """Four-neighbor Laplacian for positions or 3x3 bilateral for Lab."""
    total = np.zeros_like(grid)
    weights = np.zeros_like(grid[..., :1])
    h, w = grid.shape[:2]
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            d2 = dx*dx + dy*dy
            if not bilateral and d2 != 1:
                continue
            target = (slice(max(0, -dy), min(h, h-dy)), slice(max(0, -dx), min(w, w-dx)))
            other = grid[max(0, dy):h+min(0, dy), max(0, dx):w+min(0, dx)]
            weight = 1.
            if bilateral:
                diff = grid[target] - other
                weight = np.exp(-.5 * (d2 + (diff*diff).sum(axis=2, keepdims=True)/100))
            total[target] += weight * other
            weights[target] += weight
    mean = np.divide(total, weights, out=grid.copy(), where=weights > 0)
    return mean if bilateral else .6 * grid + .4 * mean


class Regions:
    """One region per output cell, with a fixed local SLIC search neighborhood."""

    def __init__(self, image, grid_size):
        w, h = image.size
        cols, rows = grid_size
        self.shape = rows, cols
        self.n = rows * cols
        self.spatial_weight = 10 * np.sqrt(self.n / (w*h))
        self.lab = to_lab(np.asarray(image.convert("RGB")).reshape(-1, 3))
        self.alpha = (np.asarray(image.getchannel("A")).ravel() / 255.
                      if image.mode == "RGBA" else np.ones(w*h))
        self.x = np.tile(np.arange(w, dtype=np.float32) + .5, h)
        self.y = np.repeat(np.arange(h, dtype=np.float32) + .5, w)
        self.home = ((self.y * rows / h).astype(np.int32) * cols
                     + (self.x * cols / w).astype(np.int32))
        ids = np.arange(self.n, dtype=np.int32).reshape(self.shape)
        padded = np.pad(ids, 1, mode="edge")
        self.neighbors = [padded[i:i+rows, j:j+cols].ravel()
                          for i in range(3) for j in range(3)
                          if (i != 1 or j != 1) and (rows > 1 or i == 1)
                          and (cols > 1 or j == 1)]
        self.positions = np.column_stack(((ids.ravel() % cols + .5)*w/cols,
                                          (ids.ravel() // cols + .5)*h/rows))
        self.mean = np.average(self.lab, axis=0, weights=self.alpha)
        self.means = np.tile(self.mean, (self.n, 1))
        self.spatial_fixed = False
        self.update(self.home)

    def update(self, labels):
        count = np.bincount(labels, minlength=self.n)
        mass = np.bincount(labels, self.alpha, minlength=self.n)
        coords = np.column_stack([np.bincount(labels, v, minlength=self.n)
                                  for v in (self.x, self.y)])
        np.divide(coords, count[:, None], out=self.positions, where=count[:, None] > 0)
        self.positions = smooth(self.positions.reshape(*self.shape, 2)).reshape(-1, 2)
        sums = np.column_stack([np.bincount(labels, self.alpha*v, minlength=self.n)
                                for v in self.lab.T])
        np.divide(sums, mass[:, None], out=self.means, where=mass[:, None] > 0)
        self.filtered = smooth(self.means.reshape(*self.shape, 3), True).reshape(-1, 3)
        self.prior = mass / np.maximum(count, 1)
        self.prior /= self.prior.sum()
        self.labels = labels

    def refine(self, colors):
        # Equation 4.1 uses a sum of Euclidean distances, not squared distances.
        px, py = self.positions.astype(np.float32).T.copy()
        channels = colors.astype(np.float32).T.copy()

        uniform = np.all(colors == colors[0])
        if uniform and self.spatial_fixed:
            return

        def distance(ids):
            spatial = np.sqrt((px[ids]-self.x)**2 + (py[ids]-self.y)**2)
            if uniform:
                return spatial
            delta = sum((c[ids]-v)**2 for c, v in zip(channels, self.lab.T))
            return np.sqrt(delta) + self.spatial_weight * spatial

        best = distance(self.home)
        labels = self.home.copy()
        for neighbor in self.neighbors:
            ids = neighbor[self.home]
            cost = distance(ids)
            np.copyto(labels, ids, where=cost < best)
            np.minimum(best, cost, out=best)
        changed = not np.array_equal(labels, self.labels)
        self.spatial_fixed = uniform and not changed
        if changed:
            self.update(labels)


def principal(points, weights):
    center = np.average(points, axis=0, weights=weights)
    diff = points - center
    covariance = (diff.T * weights) @ diff / weights.sum()
    values, vectors = np.linalg.eigh(covariance)
    return values[-1], vectors[:, -1]


def associate(points, palette, masses, temperature):
    """Equations 4.2–4.4. Subtract the row maximum before exponentiation."""
    distances = sum((v[:, None] - c)**2 for v, c in zip(points.T, palette.T))
    scores = np.log(np.maximum(masses, 1e-300)) - np.sqrt(distances) / temperature
    probs = np.exp(scores - scores.max(axis=1, keepdims=True))
    return probs / probs.sum(axis=1, keepdims=True)


def expand(points, joint, palette, limit):
    """Promote separated pairs and merge the remaining pairs by mass."""
    pairs = palette.reshape(-1, 2, 3)
    gap = np.linalg.norm(pairs[:, 0] - pairs[:, 1], axis=1)
    candidates = np.argsort(-gap)[:limit - len(pairs)]
    split = set(candidates[gap[candidates] > 1.0])
    groups = []
    for i in range(len(pairs)):
        if i in split:
            groups.extend([joint[:, 2*i], joint[:, 2*i+1]])
        else:
            groups.append(joint[:, 2*i] + joint[:, 2*i+1])
    weights = np.column_stack(groups)
    masses = weights.sum(axis=0)
    alive = masses > 1e-100
    weights, masses = weights[:, alive], masses[alive]
    centers = weights.T @ points / masses[:, None]
    return centers, masses, weights


def optimize(regions, limit):
    points = regions.filtered
    weights = regions.prior[:, None]
    palette, masses = regions.mean[None, :], np.ones(1)
    variance, _ = principal(points, regions.prior)
    temperature = max(1., 2.2 * variance)
    assigned = np.zeros(regions.n, dtype=int)
    while True:
        paired = len(palette) < limit
        if paired:
            # Perturb each pair along its own major axis (section 4.6.3).
            axes = np.array([principal(points, w)[1] for w in weights.T])
            palette = np.repeat(palette, 2, axis=0)
            palette[::2] -= .4 * axes
            palette[1::2] += .4 * axes
            masses = np.repeat(masses / 2, 2)
            assigned *= 2

        # Bound refinement at each temperature in case hard labels oscillate.
        for _ in range(40):
            regions.refine(palette[assigned])
            points = regions.filtered
            probs = associate(points, palette, masses, temperature)
            assigned = probs.argmax(axis=1)
            joint = probs * regions.prior[:, None]
            masses = joint.sum(axis=0)
            updated = np.divide(joint.T @ points, masses[:, None],
                                out=palette.copy(), where=masses[:, None] > 0)
            change = np.linalg.norm(updated - palette, axis=1).sum()
            palette = updated
            if change < .05:
                break

        previous = len(palette) // 2 if paired else len(palette)
        if paired:
            palette, masses, weights = expand(points, joint, palette, limit)
            assigned = associate(points, palette, masses, temperature).argmax(axis=1)
        if temperature == 1 and len(palette) == previous:
            return palette, assigned
        temperature = max(1., temperature * .7)


def abstract(image, grid_size, colors=64, saturation=1.1):
    """Return an RGB palette image with optional separate block opacity."""
    if image.mode == "RGBA" and not image.getchannel("A").getbbox():
        return Image.new("RGBA", grid_size)
    regions = Regions(image, grid_size)
    palette, indices = optimize(regions, min(colors, regions.n))
    rgb = to_rgb(palette, saturation)[indices].reshape(*regions.shape, 3)
    result = Image.fromarray(rgb)
    if image.mode == "RGBA":
        result.putalpha(image.getchannel("A").resize(grid_size, Image.Resampling.BOX))
    return result
