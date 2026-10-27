# lightly — local API reference


<a id="-docs-lightly-ai-self-supervised-learning-examples-dino-html"></a>

## Source: https://docs.lightly.ai/self-supervised-learning/examples/dino.html

# DINO[ï](#dino "Permalink to this heading")

DINO (Distillation with No Labels) [0](#id6) is a self-supervised learning framework for
visual representation learning using knowledge distillation. It trains a student network
to match the output of a momentum-averaged teacher network without requiring labeled
data. DINO uses a self-distillation objective with a cross-entropy loss between the
student and teacher outputs, avoiding the need for contrastive pairs. Key elements
include centering and sharpening mechanisms to stabilize training, multi-crop
augmentation for efficient learning, and the ability to learn semantically meaningful
features without supervision. DINO achieves strong performance on image clustering,
segmentation, and zero-shot transfer tasks, demonstrating the emergence of
object-centric representations.

## Key Components[ï](#key-components "Permalink to this heading")

* **Data Augmentations**: DINO [0](#id6) uses random cropping, resizing, color jittering, and
  Gaussian blur to create diverse views of the same image. In particular, DINO
  generates two global views and multiple local views that are smaller crops of the
  original image.
* **Backbone**: Vision transformers, such as ViTs, and convolutional neural networks,
  such as ResNets, are employed to encode augmented images into feature representations.
* **Projection Head**: A multilayer perceptron (MLP) maps features to a distribution
  over a set of learnable clusters.
* **Distillation Loss**: The self-distillation loss encourages similarity between the
  student and teacher output distributions when processing independent views of the same
  image.

## Good to Know[ï](#good-to-know "Permalink to this heading")

* **Backbone Networks**: DINO [0](#id6) works well with transformer and convolutional neural
  :   network architectures.
* **Feature Quality**: DINO [0](#id6) learns particularly strong features without fine-tuning
  :   on downstream tasks. This is especially useful for clustering or
      k-Nearest Neighbors (kNN) classification.

Reference:

> 0([1](#id2),[2](#id3),[3](#id4),[4](#id5))
> :   [Emerging Properties in Self-Supervised Vision Transformers, 2021](https://arxiv.org/abs/2104.14294)

PyTorchLightningLightning Distributed

[![../_images/colab-badge.svg](../_images/colab-badge.svg)](https://colab.research.google.com/github/lightly-ai/lightly/blob/master/examples/notebooks/pytorch/dino.ipynb)

This example can be run from the command line with:

```
python lightly/examples/pytorch/dino.py
```

```
# This example requires the following dependencies to be installed:
# pip install lightly

# Note: The model and training settings do not follow the reference settings
# from the paper. The settings are chosen such that the example can easily be
# run on a small dataset with a single GPU.

import copy

import torch
import torchvision
from torch import nn

from lightly.loss import DINOLoss
from lightly.models.modules import DINOProjectionHead
from lightly.models.utils import deactivate_requires_grad, update_momentum
from lightly.transforms.dino_transform import DINOTransform
from lightly.utils.scheduler import cosine_schedule

class DINO(torch.nn.Module):
    def __init__(self, backbone, input_dim):
        super().__init__()
        self.student_backbone = backbone
        self.student_head = DINOProjectionHead(
            input_dim, 512, 64, 2048, freeze_last_layer=1
        )
        self.teacher_backbone = copy.deepcopy(backbone)
        self.teacher_head = DINOProjectionHead(input_dim, 512, 64, 2048)
        deactivate_requires_grad(self.teacher_backbone)
        deactivate_requires_grad(self.teacher_head)

    def forward(self, x):
        y = self.student_backbone(x).flatten(start_dim=1)
        z = self.student_head(y)
        return z

    def forward_teacher(self, x):
        y = self.teacher_backbone(x).flatten(start_dim=1)
        z = self.teacher_head(y)
        return z

resnet = torchvision.models.resnet18()
backbone = nn.Sequential(*list(resnet.children())[:-1])
input_dim = 512
# instead of a resnet you can also use a vision transformer backbone as in the
# original paper (you might have to reduce the batch size in this case):
# backbone = torch.hub.load('facebookresearch/dino:main', 'dino_vits16', pretrained=False)
# input_dim = backbone.embed_dim

model = DINO(backbone, input_dim)

device = "cuda" if torch.cuda.is_available() else "cpu"
model.to(device)

transform = DINOTransform()

# we ignore object detection annotations by setting target_transform to return 0
def target_transform(t):
    return 0

dataset = torchvision.datasets.VOCDetection(
    "datasets/pascal_voc",
    download=True,
    transform=transform,
    target_transform=target_transform,
)
# or create a dataset from a folder containing images or videos:
# dataset = LightlyDataset("path/to/folder")

dataloader = torch.utils.data.DataLoader(
    dataset,
    batch_size=64,
    shuffle=True,
    drop_last=True,
    num_workers=8,
)

criterion = DINOLoss(
    output_dim=2048,
    warmup_teacher_temp_epochs=5,
)
# move loss to correct device because it also contains parameters
criterion = criterion.to(device)

optimizer = torch.optim.Adam(model.parameters(), lr=0.001)

epochs = 10

print("Starting Training")
for epoch in range(epochs):
    total_loss = 0
    momentum_val = cosine_schedule(epoch, epochs, 0.996, 1)
    for batch in dataloader:
        views = batch[0]
        update_momentum(model.student_backbone, model.teacher_backbone, m=momentum_val)
        update_momentum(model.student_head, model.teacher_head, m=momentum_val)
        views = [view.to(device) for view in views]
        global_views = views[:2]
        teacher_out = [model.forward_teacher(view) for view in global_views]
        student_out = [model.forward(view) for view in views]
        loss = criterion(teacher_out, student_out, epoch=epoch)
        total_loss += loss.detach()
        loss.backward()
        # We only cancel gradients of student head.
        model.student_head.cancel_last_layer_gradients(current_epoch=epoch)
        optimizer.step()
        optimizer.zero_grad()

    avg_loss = total_loss / len(dataloader)
    print(f"epoch: {epoch:>02}, loss: {avg_loss:.5f}")
```

[![../_images/colab-badge.svg](../_images/colab-badge.svg)](https://colab.research.google.com/github/lightly-ai/lightly/blob/master/examples/notebooks/pytorch_lightning/dino.ipynb)

This example can be run from the command line with:

```
python lightly/examples/pytorch_lightning/dino.py
```

```
# This example requires the following dependencies to be installed:
# pip install lightly

# Note: The model and training settings do not follow the reference settings
# from the paper. The settings are chosen such that the example can easily be
# run on a small dataset with a single GPU.

import copy

import pytorch_lightning as pl
import torch
import torchvision
from torch import nn

from lightly.loss import DINOLoss
from lightly.models.modules import DINOProjectionHead
from lightly.models.utils import deactivate_requires_grad, update_momentum
from lightly.transforms.dino_transform import DINOTransform
from lightly.utils.scheduler import cosine_schedule

class DINO(pl.LightningModule):
    def __init__(self):
        super().__init__()
        resnet = torchvision.models.resnet18()
        backbone = nn.Sequential(*list(resnet.children())[:-1])
        input_dim = 512
        # instead of a resnet you can also use a vision transformer backbone as in the
        # original paper (you might have to reduce the batch size in this case):
        # backbone = torch.hub.load('facebookresearch/dino:main', 'dino_vits16', pretrained=False)
        # input_dim = backbone.embed_dim

        self.student_backbone = backbone
        self.student_head = DINOProjectionHead(
            input_dim, 512, 64, 2048, freeze_last_layer=1
        )
        self.teacher_backbone = copy.deepcopy(backbone)
        self.teacher_head = DINOProjectionHead(input_dim, 512, 64, 2048)
        deactivate_requires_grad(self.teacher_backbone)
        deactivate_requires_grad(self.teacher_head)

        self.criterion = DINOLoss(output_dim=2048, warmup_teacher_temp_epochs=5)

    def forward(self, x):
        y = self.student_backbone(x).flatten(start_dim=1)
        z = self.student_head(y)
        return z

    def forward_teacher(self, x):
        y = self.teacher_backbone(x).flatten(start_dim=1)
        z = self.teacher_head(y)
        return z

    def training_step(self, batch, batch_idx):
        momentum = cosine_schedule(self.current_epoch, 10, 0.996, 1)
        update_momentum(self.student_backbone, self.teacher_backbone, m=momentum)
        update_momentum(self.student_head, self.teacher_head, m=momentum)
        views = batch[0]
        views = [view.to(self.device) for view in views]
        global_views = views[:2]
        teacher_out = [self.forward_teacher(view) for view in global_views]
        student_out = [self.forward(view) for view in views]
        loss = self.criterion(teacher_out, student_out, epoch=self.current_epoch)
        return loss

    def on_after_backward(self):
        self.student_head.cancel_last_layer_gradients(current_epoch=self.current_epoch)

    def configure_optimizers(self):
        optim = torch.optim.Adam(self.parameters(), lr=0.001)
        return optim

model = DINO()

transform = DINOTransform()
# we ignore object detection annotations by setting target_transform to return 0

def target_transform(t):
    return 0

dataset = torchvision.datasets.VOCDetection(
    "datasets/pascal_voc",
    download=True,
    transform=transform,
    target_transform=target_transform,
)
# or create a dataset from a folder containing images or videos:
# dataset = LightlyDataset("path/to/folder")

dataloader = torch.utils.data.DataLoader(
    dataset,
    batch_size=64,
    shuffle=True,
    drop_last=True,
    num_workers=8,
)

accelerator = "gpu" if torch.cuda.is_available() else "cpu"

trainer = pl.Trainer(max_epochs=10, devices=1, accelerator=accelerator)
trainer.fit(model=model, train_dataloaders=dataloader)
```

[![../_images/colab-badge.svg](../_images/colab-badge.svg)](https://colab.research.google.com/github/lightly-ai/lightly/blob/master/examples/notebooks/pytorch_lightning_distributed/dino.ipynb)

This example runs on multiple gpus using Distributed Data Parallel (DDP)
training with Pytorch Lightning. At least one GPU must be available on
the system. The example can be run from the command line with:

```
python lightly/examples/pytorch_lightning_distributed/dino.py
```

The model differs in the following ways from the non-distributed
implementation:

* Distributed Data Parallel is enabled
* Synchronized Batch Norm is used in place of standard Batch Norm
* Distributed Sampling is used in the dataloader

Note that Synchronized Batch Norm is optional and the model can also be
trained without it. Without Synchronized Batch Norm the batch norm for
each GPU is only calculated based on the features on that specific GPU.
Distributed Sampling makes sure that each distributed process sees only
a subset of the data.

```
# This example requires the following dependencies to be installed:
# pip install lightly

# Note: The model and training settings do not follow the reference settings
# from the paper. The settings are chosen such that the example can easily be
# run on a small dataset with a single GPU.

import copy

import pytorch_lightning as pl
import torch
import torchvision
from torch import nn

from lightly.loss import DINOLoss
from lightly.models.modules import DINOProjectionHead
from lightly.models.utils import deactivate_requires_grad, update_momentum
from lightly.transforms.dino_transform import DINOTransform
from lightly.utils.scheduler import cosine_schedule

class DINO(pl.LightningModule):
    def __init__(self):
        super().__init__()
        resnet = torchvision.models.resnet18()
        backbone = nn.Sequential(*list(resnet.children())[:-1])
        input_dim = 512
        # instead of a resnet you can also use a vision transformer backbone as in the
        # original paper (you might have to reduce the batch size in this case):
        # backbone = torch.hub.load('facebookresearch/dino:main', 'dino_vits16', pretrained=False)
        # input_dim = backbone.embed_dim

        self.student_backbone = backbone
        self.student_head = DINOProjectionHead(
            input_dim, 512, 64, 2048, freeze_last_layer=1
        )
        self.teacher_backbone = copy.deepcopy(backbone)
        self.teacher_head = DINOProjectionHead(input_dim, 512, 64, 2048)
        deactivate_requires_grad(self.teacher_backbone)
        deactivate_requires_grad(self.teacher_head)

        self.criterion = DINOLoss(output_dim=2048, warmup_teacher_temp_epochs=5)

    def forward(self, x):
        y = self.student_backbone(x).flatten(start_dim=1)
        z = self.student_head(y)
        return z

    def forward_teacher(self, x):
        y = self.teacher_backbone(x).flatten(start_dim=1)
        z = self.teacher_head(y)
        return z

    def training_step(self, batch, batch_idx):
        momentum = cosine_schedule(self.current_epoch, 10, 0.996, 1)
        update_momentum(self.student_backbone, self.teacher_backbone, m=momentum)
        update_momentum(self.student_head, self.teacher_head, m=momentum)
        views = batch[0]
        views = [view.to(self.device) for view in views]
        global_views = views[:2]
        teacher_out = [self.forward_teacher(view) for view in global_views]
        student_out = [self.forward(view) for view in views]
        loss = self.criterion(teacher_out, student_out, epoch=self.current_epoch)
        return loss

    def on_after_backward(self):
        self.student_head.cancel_last_layer_gradients(current_epoch=self.current_epoch)

    def configure_optimizers(self):
        optim = torch.optim.Adam(self.parameters(), lr=0.001)
        return optim

model = DINO()

transform = DINOTransform()

# we ignore object detection annotations by setting target_transform to return 0
def target_transform(t):
    return 0

dataset = torchvision.datasets.VOCDetection(
    "datasets/pascal_voc",
    download=True,
    transform=transform,
    target_transform=target_transform,
)
# or create a dataset from a folder containing images or videos:
# dataset = LightlyDataset("path/to/folder")

dataloader = torch.utils.data.DataLoader(
    dataset,
    batch_size=64,
    shuffle=True,
    drop_last=True,
    num_workers=8,
)

# Train with DDP and use Synchronized Batch Norm for a more accurate batch norm
# calculation. Distributed sampling is also enabled with replace_sampler_ddp=True.
trainer = pl.Trainer(
    max_epochs=10,
    devices="auto",
    accelerator="gpu",
    strategy="ddp",
    sync_batchnorm=True,
    use_distributed_sampler=True,  # or replace_sampler_ddp=True for PyTorch Lightning <2.0
)
trainer.fit(model=model, train_dataloaders=dataloader)
```

<a id="ocs-lightly-ai-self-supervised-learning-examples-simclr-html"></a>

## Source: https://docs.lightly.ai/self-supervised-learning/examples/simclr.html

# SimCLR[ï](#simclr "Permalink to this heading")

SimCLR is a self-supervised framework for visual representation learning using contrastive methods. It learns by creating two augmented views of the same imageâusing random cropping, color jitter, and Gaussian blurâthen maximizing agreement between these augmented views while separating them from other images. Key findings include the importance of strong compositions of data augmentations, a nonlinear projection head that boosts representation quality, and the advantages of large batch sizes. Combined, these elements allow SimCLR to approach or match supervised performance on ImageNet and achieve strong transfer and semi-supervised learning results.

## Key Components[ï](#key-components "Permalink to this heading")

* **Data Augmentations**: SimCLR uses random cropping, resizing, color jittering, and Gaussian blur to create diverse views of the same image.
* **Backbone**: Convolutional neural networks, such as ResNet, are employed to encode augmented images into feature representations.
* **Projection Head**: A multilayer perceptron (MLP) maps features into a space where contrastive loss is applied, enhancing representation quality.
* **Contrastive Loss**: The normalized temperature-scaled cross-entropy loss (NT-Xent) encourages similar pairs to align and dissimilar pairs to diverge.

## Good to Know[ï](#good-to-know "Permalink to this heading")

* **Backbone Networks**: SimCLR is specifically optimized for convolutional neural networks, with a focus on ResNet architectures. We do not recommend using it with transformer-based models.
* **Learning Paradigm**: SimCLR is based on contrastive learning which makes it sensitive to the augmentations you pick and the method benefits from larger batch sizes.

Reference:
:   [A Simple Framework for Contrastive Learning of Visual Representations, 2020](https://arxiv.org/abs/2002.05709)

Tutorials:
:   [Tutorial 3: Train SimCLR on Clothing](../tutorials/package/tutorial_simclr_clothing.html#lightly-simclr-tutorial-3)

PyTorchLightningLightning Distributed

[![../_images/colab-badge.svg](../_images/colab-badge.svg)](https://colab.research.google.com/github/lightly-ai/lightly/blob/master/examples/notebooks/pytorch/simclr.ipynb)

This example can be run from the command line with:

```
python lightly/examples/pytorch/simclr.py
```

```
# This example requires the following dependencies to be installed:
# pip install lightly

# Note: The model and training settings do not follow the reference settings
# from the paper. The settings are chosen such that the example can easily be
# run on a small dataset with a single GPU.

import torch
import torchvision
from torch import nn

from lightly.loss import NTXentLoss
from lightly.models.modules import SimCLRProjectionHead
from lightly.transforms.simclr_transform import SimCLRTransform

class SimCLR(nn.Module):
    def __init__(self, backbone):
        super().__init__()
        self.backbone = backbone
        self.projection_head = SimCLRProjectionHead(512, 512, 128)

    def forward(self, x):
        x = self.backbone(x).flatten(start_dim=1)
        z = self.projection_head(x)
        return z

resnet = torchvision.models.resnet18()
backbone = nn.Sequential(*list(resnet.children())[:-1])
model = SimCLR(backbone)

device = "cuda" if torch.cuda.is_available() else "cpu"
model.to(device)

transform = SimCLRTransform(input_size=32, gaussian_blur=0.0)
dataset = torchvision.datasets.CIFAR10(
    "datasets/cifar10", download=True, transform=transform
)
# or create a dataset from a folder containing images or videos:
# dataset = LightlyDataset("path/to/folder", transform=transform)

dataloader = torch.utils.data.DataLoader(
    dataset,
    batch_size=256,
    shuffle=True,
    drop_last=True,
    num_workers=8,
)

criterion = NTXentLoss()
optimizer = torch.optim.SGD(model.parameters(), lr=0.06)

print("Starting Training")
for epoch in range(10):
    total_loss = 0
    for batch in dataloader:
        x0, x1 = batch[0]
        x0 = x0.to(device)
        x1 = x1.to(device)
        z0 = model(x0)
        z1 = model(x1)
        loss = criterion(z0, z1)
        total_loss += loss.detach()
        loss.backward()
        optimizer.step()
        optimizer.zero_grad()
    avg_loss = total_loss / len(dataloader)
    print(f"epoch: {epoch:>02}, loss: {avg_loss:.5f}")
```

[![../_images/colab-badge.svg](../_images/colab-badge.svg)](https://colab.research.google.com/github/lightly-ai/lightly/blob/master/examples/notebooks/pytorch_lightning/simclr.ipynb)

This example can be run from the command line with:

```
python lightly/examples/pytorch_lightning/simclr.py
```

```
# This example requires the following dependencies to be installed:
# pip install lightly

# Note: The model and training settings do not follow the reference settings
# from the paper. The settings are chosen such that the example can easily be
# run on a small dataset with a single GPU.

import pytorch_lightning as pl
import torch
import torchvision
from torch import nn

from lightly.loss import NTXentLoss
from lightly.models.modules import SimCLRProjectionHead
from lightly.transforms.simclr_transform import SimCLRTransform

class SimCLR(pl.LightningModule):
    def __init__(self):
        super().__init__()
        resnet = torchvision.models.resnet18()
        self.backbone = nn.Sequential(*list(resnet.children())[:-1])
        self.projection_head = SimCLRProjectionHead(512, 2048, 2048)
        self.criterion = NTXentLoss()

    def forward(self, x):
        x = self.backbone(x).flatten(start_dim=1)
        z = self.projection_head(x)
        return z

    def training_step(self, batch, batch_index):
        (x0, x1) = batch[0]
        z0 = self.forward(x0)
        z1 = self.forward(x1)
        loss = self.criterion(z0, z1)
        return loss

    def configure_optimizers(self):
        optim = torch.optim.SGD(self.parameters(), lr=0.06)
        return optim

model = SimCLR()

transform = SimCLRTransform(input_size=32)
dataset = torchvision.datasets.CIFAR10(
    "datasets/cifar10", download=True, transform=transform
)
# or create a dataset from a folder containing images or videos:
# dataset = LightlyDataset("path/to/folder", transform=transform)

dataloader = torch.utils.data.DataLoader(
    dataset,
    batch_size=256,
    shuffle=True,
    drop_last=True,
    num_workers=8,
)

accelerator = "gpu" if torch.cuda.is_available() else "cpu"

trainer = pl.Trainer(max_epochs=10, devices=1, accelerator=accelerator)
trainer.fit(model=model, train_dataloaders=dataloader)
```

[![../_images/colab-badge.svg](../_images/colab-badge.svg)](https://colab.research.google.com/github/lightly-ai/lightly/blob/master/examples/notebooks/pytorch_lightning_distributed/simclr.ipynb)

This example runs on multiple gpus using Distributed Data Parallel (DDP)
training with Pytorch Lightning. At least one GPU must be available on
the system. The example can be run from the command line with:

```
python lightly/examples/pytorch_lightning_distributed/simclr.py
```

The model differs in the following ways from the non-distributed
implementation:

* Distributed Data Parallel is enabled
* Synchronized Batch Norm is used in place of standard Batch Norm
* Features are gathered from all GPUs before the loss is calculated

Note that Synchronized Batch Norm and feature gathering are optional and
the model can also be trained without them. Without Synchronized Batch
Norm and feature gathering the batch norm and loss for each GPU are
only calculated based on the features on that specific GPU.

```
# This example requires the following dependencies to be installed:
# pip install lightly

import pytorch_lightning as pl
import torch
import torchvision
from torch import nn

from lightly.loss import NTXentLoss
from lightly.models.modules import SimCLRProjectionHead
from lightly.transforms.simclr_transform import SimCLRTransform

class SimCLR(pl.LightningModule):
    def __init__(self):
        super().__init__()
        resnet = torchvision.models.resnet18()
        self.backbone = nn.Sequential(*list(resnet.children())[:-1])
        self.projection_head = SimCLRProjectionHead(512, 2048, 2048)

        # enable gather_distributed to gather features from all gpus
        # before calculating the loss
        self.criterion = NTXentLoss(gather_distributed=True)

    def forward(self, x):
        x = self.backbone(x).flatten(start_dim=1)
        z = self.projection_head(x)
        return z

    def training_step(self, batch, batch_index):
        (x0, x1) = batch[0]
        z0 = self.forward(x0)
        z1 = self.forward(x1)
        loss = self.criterion(z0, z1)
        return loss

    def configure_optimizers(self):
        optim = torch.optim.SGD(self.parameters(), lr=0.06)
        return optim

model = SimCLR()

transform = SimCLRTransform(input_size=32)
dataset = torchvision.datasets.CIFAR10(
    "datasets/cifar10", download=True, transform=transform
)
# or create a dataset from a folder containing images or videos:
# dataset = LightlyDataset("path/to/folder", transform=transform)

dataloader = torch.utils.data.DataLoader(
    dataset,
    batch_size=256,
    shuffle=True,
    drop_last=True,
    num_workers=8,
)

# Train with DDP and use Synchronized Batch Norm for a more accurate batch norm
# calculation. Distributed sampling is also enabled with replace_sampler_ddp=True.
trainer = pl.Trainer(
    max_epochs=10,
    devices="auto",
    accelerator="gpu",
    strategy="ddp",
    sync_batchnorm=True,
    use_distributed_sampler=True,  # or replace_sampler_ddp=True for PyTorch Lightning <2.0
)
trainer.fit(model=model, train_dataloaders=dataloader)
```

<a id="ocs-lightly-ai-self-supervised-learning-examples-dinov2-html"></a>

## Source: https://docs.lightly.ai/self-supervised-learning/examples/dinov2.html

# DINOv2[ï](#dinov2 "Permalink to this heading")

DINOv2 (DIstillation with NO labels v2) [0](#id7) is an advanced self-supervised learning framework developed by Meta AI for robust visual representation learning without labeled data. Extending the original DINO [1](#id8) approach, DINOv2 trains a student network to match outputs from a momentum-averaged teacher network. By leveraging self-distillation objectives at both image and patch levels, enhances both global and local feature learning. Combined with other various innovations in both the training recipe and efficient training implementation, DINOv2 exhibits state-of-the-art performance across various computer vision tasks, including classification, segmentation, and depth estimation, without the necessity for task-specific fine-tuning.

## Key Components[ï](#key-components "Permalink to this heading")

* **Multi-level Objectives**: DINOv2 employs DINO loss for the image-level objective and iBOT [2](#id9) loss for patch-level objective. This multi-level approach enhances both global and local feature representations, significantly improving performance on dense prediction tasks like segmentation and depth estimation.
* **KoLeo Regularizer**: DINOv2 introduces the KoLeo regularizer [3](#id10), which promotes uniform spreading of features within a batch, significantly enhancing the quality of nearest-neighbor retrieval tasks without negatively affecting performance on dense downstream tasks.

## Good to Know[ï](#good-to-know "Permalink to this heading")

* **SOTA out-of-the-box**: DINOv2 currently represents the state-of-the-art (SOTA) among self-supervised learning (SSL) methods in computer vision, outperforming existing frameworks in various benchmarks.
* **Relation to other SSL methods**: DINOv2 can be seen as a combination of DINO and iBOT losses with the centering of SwAV [4](#id11).

Reference:

> [0](#id2)
> :   [DINOv2: Learning Robust Visual Features without Supervision, 2023](https://arxiv.org/abs/2304.07193)
>
> [1](#id3)
> :   [Emerging Properties in Self-Supervised Vision Transformers, 2021](https://arxiv.org/abs/2104.14294)
>
> [2](#id4)
> :   [iBOT: Image BERT Pre-Training with Online Tokenizer, 2021](https://arxiv.org/abs/2111.07832)
>
> [3](#id5)
> :   [Spreading vectors for similarity search, 2018](https://arxiv.org/abs/1806.03198)
>
> [4](#id6)
> :   [Unsupervised Learning of Visual Features by Contrasting Cluster Assignments, 2020](https://arxiv.org/abs/2006.09882)

PyTorchLightningLightning Distributed

[![../_images/colab-badge.svg](../_images/colab-badge.svg)](https://colab.research.google.com/github/lightly-ai/lightly/blob/master/examples/notebooks/pytorch/dinov2.ipynb)

This example can be run from the command line with:

```
python lightly/examples/pytorch/dinov2.py
```

```
# This example requires the following dependencies to be installed:
# pip install lightly

# Note: The model and training settings do not follow the reference settings
# from the paper. The settings are chosen such that the example can easily be
# run on a small dataset with a single GPU.

import copy
from functools import partial

import torch
import torchvision
from timm.models.vision_transformer import vit_small_patch16_224
from torch import Tensor
from torch.nn import Module
from torch.optim import AdamW

from lightly.loss import DINOLoss, IBOTPatchLoss, KoLeoLoss
from lightly.models.modules import DINOv2ProjectionHead, MaskedVisionTransformerTIMM
from lightly.models.utils import (
    random_block_mask,
    update_drop_path_rate,
    update_momentum,
)
from lightly.transforms.dino_transform import DINOTransform
from lightly.utils.scheduler import cosine_schedule, linear_warmup_schedule

def freeze_eval_module(module: Module) -> None:
    """Freeze the parameters of a module."""
    for param in module.parameters():
        param.requires_grad = False
    module.eval()

class DINOv2Head(Module):
    def __init__(
        self, dino_head: DINOv2ProjectionHead, ibot_head: DINOv2ProjectionHead
    ) -> None:
        super().__init__()
        self.dino_head = dino_head
        self.ibot_head = ibot_head

class DINOv2(Module):
    def __init__(
        self,
        ibot_separate_head: bool = False,
    ) -> None:
        super().__init__()

        # Backbones
        vit_teacher = vit_small_patch16_224(
            pos_embed="learn",
            dynamic_img_size=True,
            init_values=1e-5,
        )
        self.teacher_backbone = MaskedVisionTransformerTIMM(
            vit=vit_teacher,
            antialias=False,
            pos_embed_initialization="skip",
        )
        self.student_backbone = copy.deepcopy(self.teacher_backbone)
        update_drop_path_rate(
            self.student_backbone.vit,
            drop_path_rate=0.1,  # we recommend using smaller rates like 0.1 for vit-s-14
            mode="uniform",
        )

        freeze_eval_module(self.teacher_backbone)

        # Heads
        dino_head = partial(
            DINOv2ProjectionHead,
            input_dim=384,
        )

        teacher_dino_head = dino_head()
        student_dino_head = dino_head()

        ibot_head = partial(
            DINOv2ProjectionHead,
            input_dim=384,
        )

        if ibot_separate_head:
            teacher_ibot_head = ibot_head()
            student_ibot_head = ibot_head()
        else:
            teacher_ibot_head = teacher_dino_head
            student_ibot_head = student_dino_head

        self.teacher_head = DINOv2Head(
            dino_head=teacher_dino_head,
            ibot_head=teacher_ibot_head,
        )
        self.student_head = DINOv2Head(
            dino_head=student_dino_head,
            ibot_head=student_ibot_head,
        )

        freeze_eval_module(self.teacher_head)

    def forward(self, x: Tensor) -> Tensor:
        return self.teacher_backbone(x)

    def forward_teacher(self, x: Tensor) -> tuple[Tensor, Tensor]:
        features = self.teacher_backbone.encode(x)
        cls_tokens = features[:, 0]
        return cls_tokens, features

    def forward_student(
        self, x: Tensor, mask: Tensor | None
    ) -> tuple[Tensor, Tensor | None]:
        features = self.student_backbone.encode(x, mask=mask)
        cls_tokens = features[:, 0]
        masked_features = None if mask is None else features[mask]
        return cls_tokens, masked_features

model = DINOv2()

transform = DINOTransform(
    global_crop_scale=(0.32, 1),
    local_crop_scale=(0.05, 0.32),
    n_local_views=8,
)

# We ignore object detection annotations by setting target_transform to return 0.
def target_transform(t):
    return 0

device = "cuda" if torch.cuda.is_available() else "mps"
model.to(device)

dataset = torchvision.datasets.VOCDetection(
    "datasets/pascal_voc",
    download=True,
    transform=transform,
    target_transform=target_transform,
)
# Or create a dataset from a folder containing images or videos.
# dataset = LightlyDataset("path/to/folder")

dataloader = torch.utils.data.DataLoader(
    dataset,
    batch_size=64,
    shuffle=True,
    drop_last=True,
    num_workers=8,
)

# Create the loss functions.
dino_criterion = DINOLoss()
ibot_criterion = IBOTPatchLoss()
koleo_criterion = KoLeoLoss()

# Move loss to correct device because it also contains parameters.
dino_criterion = dino_criterion.to(device)
ibot_criterion = ibot_criterion.to(device)
koleo_criterion = koleo_criterion.to(device)

optimizer = AdamW(model.parameters(), lr=0.001)

epochs = 50
num_batches = len(dataloader)
total_steps = epochs * num_batches

print("Starting Training")
for epoch in range(epochs):
    total_loss = 0
    for batch_idx, batch in enumerate(dataloader):
        views = batch[0]
        views = [view.to(device) for view in views]
        global_views = torch.cat(views[:2])
        local_views = torch.cat(views[2:])

        # Masking
        B = len(global_views)
        sequence_length = model.teacher_backbone.sequence_length
        mask = global_views.new_zeros((B, sequence_length), dtype=torch.bool)

        # Mask patches except class token.
        H, W = model.teacher_backbone.vit.patch_embed.grid_size
        assert H * W == sequence_length - 1, (
            f"Unexpected grid size: {H}x{W}, sequence_length {sequence_length}"
        )
        block_mask = random_block_mask(size=(B, H, W), device=mask.device)
        mask[:, 1:] = block_mask.flatten(start_dim=1)

        # Teacher forward
        with torch.no_grad():
            teacher_cls_token, teacher_features = model.forward_teacher(global_views)
            teacher_cls_out = model.teacher_head.dino_head.forward(teacher_cls_token)
            teacher_masked_out = model.teacher_head.ibot_head.forward(
                teacher_features[mask]
            )

        # Student forward
        (
            student_global_cls_token,
            student_global_masked_features,
        ) = model.forward_student(global_views, mask=mask)
        student_global_cls_out = model.student_head.dino_head.forward(
            student_global_cls_token
        )
        student_global_masked_out = model.student_head.ibot_head.forward(
            student_global_masked_features
        )
        student_local_cls_token, _ = model.forward_student(local_views, mask=None)
        student_local_cls_out = model.student_head.dino_head.forward(
            student_local_cls_token
        )
        student_cls_out = torch.cat([student_global_cls_out, student_local_cls_out])

        # Calculate current global step based on epoch and batch index.
        global_step = epoch * num_batches + batch_idx

        # Calculate the loss.
        teacher_temp = linear_warmup_schedule(
            step=global_step,
            warmup_steps=int(30 / epochs * total_steps),
            start_value=0.04,
            end_value=0.07,
        )
        dino_loss = dino_criterion(
            teacher_out=teacher_cls_out.chunk(2),
            student_out=student_cls_out.chunk(len(views)),
            teacher_temp=teacher_temp,
        )
        ibot_loss = ibot_criterion(
            teacher_out=teacher_masked_out,
            student_out=student_global_masked_out,
            mask=block_mask,
            teacher_temp=teacher_temp,
        )
        koleo_loss = 0.1 * sum(
            koleo_criterion(t) for t in student_global_cls_token.chunk(2)
        )
        loss = dino_loss + ibot_loss + koleo_loss

        total_loss += loss.detach()
        loss.backward()

        # Optionally zero out the learning rate of the last layer.
        if epoch < 1:
            for param_group in optimizer.param_groups:
                if "last_layer" in param_group:
                    param_group["lr"] = 0.0

        # Apply weight decay schedule.
        weight_decay = cosine_schedule(
            step=global_step,
            max_steps=total_steps,
            start_value=0.04,
            end_value=0.4,
        )

        # Update weight decay directly for all parameter groups.
        for group in optimizer.param_groups:
            if group["weight_decay"] != 0.0:
                group["weight_decay"] = weight_decay

        optimizer.step()
        optimizer.zero_grad()

        # Momentum update teacher.
        momentum = cosine_schedule(
            step=global_step,
            max_steps=total_steps,
            start_value=0.992,
            end_value=1.0,
        )
        update_momentum(model.student_backbone, model.teacher_backbone, m=momentum)
        update_momentum(model.student_head, model.teacher_head, m=momentum)

    avg_loss = total_loss / len(dataloader)
    print(f"epoch: {epoch:>02}, loss: {avg_loss:.5f}")
```

[![../_images/colab-badge.svg](../_images/colab-badge.svg)](https://colab.research.google.com/github/lightly-ai/lightly/blob/master/examples/notebooks/pytorch_lightning/dinov2.ipynb)

This example can be run from the command line with:

```
python lightly/examples/pytorch_lightning/dinov2.py
```

```
# This example requires the following dependencies to be installed:
# pip install lightly

# Note: The model and training settings do not follow the reference settings
# from the paper. The settings are chosen such that the example can easily be
# run on a small dataset with a single GPU.

import copy
from functools import partial

import pytorch_lightning as pl
import torch
import torchvision
from timm.models.vision_transformer import vit_small_patch16_224
from torch import Tensor
from torch.nn import Module
from torch.optim import AdamW

from lightly.loss import DINOLoss, IBOTPatchLoss, KoLeoLoss
from lightly.models.modules import DINOv2ProjectionHead, MaskedVisionTransformerTIMM
from lightly.models.utils import (
    random_block_mask,
    update_drop_path_rate,
    update_momentum,
)
from lightly.transforms.dino_transform import DINOTransform
from lightly.utils.scheduler import cosine_schedule, linear_warmup_schedule

def freeze_eval_module(module: Module) -> None:
    """Freeze the parameters of a module."""
    for param in module.parameters():
        param.requires_grad = False
    module.eval()

class DINOv2Head(Module):
    def __init__(
        self, dino_head: DINOv2ProjectionHead, ibot_head: DINOv2ProjectionHead
    ) -> None:
        super().__init__()
        self.dino_head = dino_head
        self.ibot_head = ibot_head

class DINOv2(pl.LightningModule):
    def __init__(
        self,
        ibot_separate_head: bool = False,
    ) -> None:
        super().__init__()
        self.save_hyperparameters()

        # Backbones
        vit_teacher = vit_small_patch16_224(
            pos_embed="learn",
            dynamic_img_size=True,
            init_values=1e-5,
        )
        self.teacher_backbone = MaskedVisionTransformerTIMM(
            vit=vit_teacher,
            antialias=False,
            pos_embed_initialization="skip",
        )
        self.student_backbone = copy.deepcopy(self.teacher_backbone)
        update_drop_path_rate(
            self.student_backbone.vit,
            drop_path_rate=0.1,  # we recommend using smaller rates like 0.1 for vit-s-14
            mode="uniform",
        )

        freeze_eval_module(self.teacher_backbone)

        # Heads
        dino_head = partial(
            DINOv2ProjectionHead,
            input_dim=384,
        )

        teacher_dino_head = dino_head()
        student_dino_head = dino_head()

        ibot_head = partial(
            DINOv2ProjectionHead,
            input_dim=384,
        )

        if ibot_separate_head:
            teacher_ibot_head = ibot_head()
            student_ibot_head = ibot_head()
        else:
            teacher_ibot_head = teacher_dino_head
            student_ibot_head = student_dino_head

        self.teacher_head = DINOv2Head(
            dino_head=teacher_dino_head,
            ibot_head=teacher_ibot_head,
        )
        self.student_head = DINOv2Head(
            dino_head=student_dino_head,
            ibot_head=student_ibot_head,
        )

        freeze_eval_module(self.teacher_head)

        # Losses
        self.dino_criterion = DINOLoss()
        self.ibot_criterion = IBOTPatchLoss()
        self.koleo_criterion = KoLeoLoss()

    def forward(self, x: Tensor) -> Tensor:
        pass

    def forward_teacher(self, x: Tensor) -> tuple[Tensor, Tensor]:
        features = self.teacher_backbone.encode(x)
        cls_tokens = features[:, 0]
        return cls_tokens, features

    def forward_student(
        self, x: Tensor, mask: Tensor | None
    ) -> tuple[Tensor, Tensor | None]:
        features = self.student_backbone.encode(x, mask=mask)
        cls_tokens = features[:, 0]
        masked_features = None if mask is None else features[mask]
        return cls_tokens, masked_features

    def training_step(
        self, batch: tuple[list[Tensor], Tensor, list[str]], batch_idx: int
    ) -> Tensor:
        views, _ = batch[0], batch[1]
        global_views = torch.cat(views[:2])
        local_views = torch.cat(views[2:])

        # Masking
        B = len(global_views)
        sequence_length = self.teacher_backbone.sequence_length
        mask = global_views.new_zeros((B, sequence_length), dtype=torch.bool)
        # Mask patches except class token.
        H, W = self.teacher_backbone.vit.patch_embed.grid_size
        assert H * W == sequence_length - 1, (
            f"Unexpected grid size: {H}x{W}, sequence_length {sequence_length}"
        )
        block_mask = random_block_mask(size=(B, H, W), device=mask.device)
        mask[:, 1:] = block_mask.flatten(start_dim=1)

        # Teacher forward
        with torch.no_grad():
            teacher_cls_token, teacher_features = self.forward_teacher(global_views)
            teacher_cls_out = self.teacher_head.dino_head.forward(teacher_cls_token)
            teacher_masked_out = self.teacher_head.ibot_head.forward(
                teacher_features[mask]
            )

        # Student forward
        student_global_cls_token, student_global_masked_features = self.forward_student(
            global_views, mask=mask
        )
        student_global_cls_out = self.student_head.dino_head.forward(
            student_global_cls_token
        )
        student_global_masked_out = self.student_head.ibot_head.forward(
            student_global_masked_features
        )

        student_local_cls_token, _ = self.forward_student(local_views, mask=None)
        student_local_cls_out = self.student_head.dino_head.forward(
            student_local_cls_token
        )
        student_cls_out = torch.cat([student_global_cls_out, student_local_cls_out])

        teacher_temp = linear_warmup_schedule(
            step=self.trainer.global_step,
            warmup_steps=int(
                30 / self.trainer.max_epochs * self.trainer.estimated_stepping_batches
            ),
            start_value=0.04,
            end_value=0.07,
        )
        dino_loss = self.dino_criterion(
            teacher_out=teacher_cls_out.chunk(2),
            student_out=student_cls_out.chunk(len(views)),
            teacher_temp=teacher_temp,
        )
        ibot_loss = self.ibot_criterion(
            teacher_out=teacher_masked_out,
            student_out=student_global_masked_out,
            mask=block_mask,
            teacher_temp=teacher_temp,
        )
        koleo_loss = 0.1 * sum(
            self.koleo_criterion(t) for t in student_global_cls_token.chunk(2)
        )
        loss = dino_loss + ibot_loss + koleo_loss

        return loss

    def configure_optimizers(self):
        optim = AdamW(self.parameters(), lr=0.001)
        return optim

    def on_before_optimizer_step(self, optimizer: AdamW, *args) -> None:
        # Optionally zero out the learning rate of the last layer.
        if self.current_epoch < 1:
            for param_group in optimizer.param_groups:
                if "last_layer" in param_group:
                    param_group["lr"] = 0.0

        # Apply weight decay schedule
        weight_decay = cosine_schedule(
            step=self.trainer.global_step,
            max_steps=self.trainer.estimated_stepping_batches,
            start_value=0.04,
            end_value=0.4,
        )
        for group in optimizer.param_groups:
            if group["weight_decay"] != 0.0:
                group["weight_decay"] = weight_decay

    def on_train_batch_end(self, outputs, batch, batch_idx):
        # Momentum update teacher.
        momentum = cosine_schedule(
            step=self.trainer.global_step,
            max_steps=self.trainer.estimated_stepping_batches,
            start_value=0.992,
            end_value=1.0,
        )
        update_momentum(self.student_backbone, self.teacher_backbone, m=momentum)
        update_momentum(self.student_head, self.teacher_head, m=momentum)

        return super().on_train_batch_end(outputs, batch, batch_idx)

model = DINOv2()

transform = DINOTransform(
    global_crop_scale=(0.32, 1),
    local_crop_scale=(0.05, 0.32),
    n_local_views=8,
)

# we ignore object detection annotations by setting target_transform to return 0
def target_transform(t):
    return 0

dataset = torchvision.datasets.VOCDetection(
    "datasets/pascal_voc",
    download=True,
    transform=transform,
    target_transform=target_transform,
)
# or create a dataset from a folder containing images or videos:
# dataset = LightlyDataset("path/to/folder")

dataloader = torch.utils.data.DataLoader(
    dataset,
    batch_size=64,
    shuffle=True,
    drop_last=True,
    num_workers=8,
)

accelerator = "gpu" if torch.cuda.is_available() else "cpu"

trainer = pl.Trainer(max_epochs=50, devices=1, accelerator=accelerator)
trainer.fit(model=model, train_dataloaders=dataloader)
```

[![../_images/colab-badge.svg](../_images/colab-badge.svg)](https://colab.research.google.com/github/lightly-ai/lightly/blob/master/examples/notebooks/pytorch_lightning_distributed/dinov2.ipynb)

This example runs on multiple gpus using Distributed Data Parallel (DDP)
training with Pytorch Lightning. At least one GPU must be available on
the system. The example can be run from the command line with:

```
python lightly/examples/pytorch_lightning_distributed/dinov2.py
```

The model differs in the following ways from the non-distributed
implementation:

* Distributed Data Parallel is enabled
* Synchronized Batch Norm is used in place of standard Batch Norm
* Distributed Sampling is used in the dataloader

Note that Synchronized Batch Norm is optional and the model can also be
trained without it. Without Synchronized Batch Norm the batch norm for
each GPU is only calculated based on the features on that specific GPU.
Distributed Sampling makes sure that each distributed process sees only
a subset of the data.

```
# This example requires the following dependencies to be installed:
# pip install lightly

# Note: The model and training settings do not follow the reference settings
# from the paper. The settings are chosen such that the example can easily be
# run on a small dataset with a single GPU.

import copy
from functools import partial

import pytorch_lightning as pl
import torch
import torchvision
from timm.models.vision_transformer import vit_small_patch16_224
from torch import Tensor
from torch.nn import Module
from torch.optim import AdamW

from lightly.loss import DINOLoss, IBOTPatchLoss, KoLeoLoss
from lightly.models.modules import DINOv2ProjectionHead, MaskedVisionTransformerTIMM
from lightly.models.utils import (
    random_block_mask,
    update_drop_path_rate,
    update_momentum,
)
from lightly.transforms.dino_transform import DINOTransform
from lightly.utils.scheduler import cosine_schedule, linear_warmup_schedule

def freeze_eval_module(module: Module) -> None:
    """Freeze the parameters of a module."""
    for param in module.parameters():
        param.requires_grad = False
    module.eval()

class DINOv2Head(Module):
    def __init__(
        self, dino_head: DINOv2ProjectionHead, ibot_head: DINOv2ProjectionHead
    ) -> None:
        super().__init__()
        self.dino_head = dino_head
        self.ibot_head = ibot_head

class DINOv2(pl.LightningModule):
    def __init__(
        self,
        ibot_separate_head: bool = False,
    ) -> None:
        super().__init__()
        self.save_hyperparameters()

        # Backbones
        vit_teacher = vit_small_patch16_224(
            pos_embed="learn",
            dynamic_img_size=True,
            init_values=1e-5,
        )
        self.teacher_backbone = MaskedVisionTransformerTIMM(
            vit=vit_teacher,
            antialias=False,
            pos_embed_initialization="skip",
        )
        self.student_backbone = copy.deepcopy(self.teacher_backbone)
        update_drop_path_rate(
            self.student_backbone.vit,
            drop_path_rate=0.1,  # we recommend using smaller rates like 0.1 for vit-s-14
            mode="uniform",
        )

        freeze_eval_module(self.teacher_backbone)

        # Heads
        dino_head = partial(
            DINOv2ProjectionHead,
            input_dim=384,
        )

        teacher_dino_head = dino_head()
        student_dino_head = dino_head()

        ibot_head = partial(
            DINOv2ProjectionHead,
            input_dim=384,
        )

        if ibot_separate_head:
            teacher_ibot_head = ibot_head()
            student_ibot_head = ibot_head()
        else:
            teacher_ibot_head = teacher_dino_head
            student_ibot_head = student_dino_head

        self.teacher_head = DINOv2Head(
            dino_head=teacher_dino_head,
            ibot_head=teacher_ibot_head,
        )
        self.student_head = DINOv2Head(
            dino_head=student_dino_head,
            ibot_head=student_ibot_head,
        )

        freeze_eval_module(self.teacher_head)

        # Losses
        self.dino_criterion = DINOLoss()
        self.ibot_criterion = IBOTPatchLoss()
        self.koleo_criterion = KoLeoLoss()

    def forward(self, x: Tensor) -> Tensor:
        pass

    def forward_teacher(self, x: Tensor) -> tuple[Tensor, Tensor]:
        features = self.teacher_backbone.encode(x)
        cls_tokens = features[:, 0]
        return cls_tokens, features

    def forward_student(
        self, x: Tensor, mask: Tensor | None
    ) -> tuple[Tensor, Tensor | None]:
        features = self.student_backbone.encode(x, mask=mask)
        cls_tokens = features[:, 0]
        masked_features = None if mask is None else features[mask]
        return cls_tokens, masked_features

    def training_step(
        self, batch: tuple[list[Tensor], Tensor, list[str]], batch_idx: int
    ) -> Tensor:
        views, _ = batch[0], batch[1]
        global_views = torch.cat(views[:2])
        local_views = torch.cat(views[2:])

        # Masking
        B = len(global_views)
        sequence_length = self.teacher_backbone.sequence_length
        mask = global_views.new_zeros((B, sequence_length), dtype=torch.bool)
        # Mask patches except class token.
        H, W = self.teacher_backbone.vit.patch_embed.grid_size
        assert H * W == sequence_length - 1, (
            f"Unexpected grid size: {H}x{W}, sequence_length {sequence_length}"
        )
        block_mask = random_block_mask(size=(B, H, W), device=mask.device)
        mask[:, 1:] = block_mask.flatten(start_dim=1)

        # Teacher forward
        with torch.no_grad():
            teacher_cls_token, teacher_features = self.forward_teacher(global_views)
            teacher_cls_out = self.teacher_head.dino_head.forward(teacher_cls_token)
            teacher_masked_out = self.teacher_head.ibot_head.forward(
                teacher_features[mask]
            )

        # Student forward
        student_global_cls_token, student_global_masked_features = self.forward_student(
            global_views, mask=mask
        )
        student_global_cls_out = self.student_head.dino_head.forward(
            student_global_cls_token
        )
        student_global_masked_out = self.student_head.ibot_head.forward(
            student_global_masked_features
        )

        student_local_cls_token, _ = self.forward_student(local_views, mask=None)
        student_local_cls_out = self.student_head.dino_head.forward(
            student_local_cls_token
        )
        student_cls_out = torch.cat([student_global_cls_out, student_local_cls_out])

        teacher_temp = linear_warmup_schedule(
            step=self.trainer.global_step,
            warmup_steps=int(
                30 / self.trainer.max_epochs * self.trainer.estimated_stepping_batches
            ),
            start_value=0.04,
            end_value=0.07,
        )
        dino_loss = self.dino_criterion(
            teacher_out=teacher_cls_out.chunk(2),
            student_out=student_cls_out.chunk(len(views)),
            teacher_temp=teacher_temp,
        )
        ibot_loss = self.ibot_criterion(
            teacher_out=teacher_masked_out,
            student_out=student_global_masked_out,
            mask=block_mask,
            teacher_temp=teacher_temp,
        )
        koleo_loss = 0.1 * sum(
            self.koleo_criterion(t) for t in student_global_cls_token.chunk(2)
        )
        loss = dino_loss + ibot_loss + koleo_loss

        return loss

    def configure_optimizers(self):
        optim = AdamW(self.parameters(), lr=0.001)
        return optim

    def on_before_optimizer_step(self, optimizer: AdamW, *args) -> None:
        # Optionally zero out the learning rate of the last layer.
        if self.current_epoch < 1:
            for param_group in optimizer.param_groups:
                if "last_layer" in param_group:
                    param_group["lr"] = 0.0

        # Apply weight decay schedule
        weight_decay = cosine_schedule(
            step=self.trainer.global_step,
            max_steps=self.trainer.estimated_stepping_batches,
            start_value=0.04,
            end_value=0.4,
        )
        for group in optimizer.param_groups:
            if group["weight_decay"] != 0.0:
                group["weight_decay"] = weight_decay

    def on_train_batch_end(self, outputs, batch, batch_idx):
        # Momentum update teacher.
        momentum = cosine_schedule(
            step=self.trainer.global_step,
            max_steps=self.trainer.estimated_stepping_batches,
            start_value=0.992,
            end_value=1.0,
        )
        update_momentum(self.student_backbone, self.teacher_backbone, m=momentum)
        update_momentum(self.student_head, self.teacher_head, m=momentum)

        return super().on_train_batch_end(outputs, batch, batch_idx)

model = DINOv2()

transform = DINOTransform(
    global_crop_scale=(0.32, 1),
    local_crop_scale=(0.05, 0.32),
    n_local_views=8,
)

# we ignore object detection annotations by setting target_transform to return 0
def target_transform(t):
    return 0

dataset = torchvision.datasets.VOCDetection(
    "datasets/pascal_voc",
    download=True,
    transform=transform,
    target_transform=target_transform,
)
# or create a dataset from a folder containing images or videos:
# dataset = LightlyDataset("path/to/folder")

dataloader = torch.utils.data.DataLoader(
    dataset,
    batch_size=64,
    shuffle=True,
    drop_last=True,
    num_workers=8,
)

# Train with DDP and use Synchronized Batch Norm for a more accurate batch norm
# calculation. Distributed sampling is also enabled with replace_sampler_ddp=True.
trainer = pl.Trainer(
    max_epochs=50,
    devices="auto",
    accelerator="gpu",
    strategy="ddp_find_unused_parameters_true",
    sync_batchnorm=True,
    use_distributed_sampler=True,  # or replace_sampler_ddp=True for PyTorch Lightning <2.0
)
trainer.fit(model=model, train_dataloaders=dataloader)
```

<a id="s-docs-lightly-ai-self-supervised-learning-lightly-loss-html"></a>

## Source: https://docs.lightly.ai/self-supervised-learning/lightly.loss.html

# lightly.loss[ï](#module-lightly.loss "Permalink to this heading")

The lightly.loss package provides loss functions for self-supervised learning.

*class* lightly.loss.barlow\_twins\_loss.BarlowTwinsLoss(*lambda\_param: float = 0.005*, *gather\_distributed: bool = False*)[ï](#lightly.loss.barlow_twins_loss.BarlowTwinsLoss "Permalink to this definition")
:   Implementation of the Barlow Twins Loss from Barlow Twins[0] paper.

    This code specifically implements the Figure Algorithm 1 from [0].
    [0] Zbontar,J. et.al, 2021, Barlow Twinsâ¦ <https://arxiv.org/abs/2103.03230>

    Examples

    ```
    >>> # initialize loss function
    >>> loss_fn = BarlowTwinsLoss()
    >>>
    >>> # generate two random transforms of images
    >>> t0 = transforms(images)
    >>> t1 = transforms(images)
    >>>
    >>> # feed through SimSiam model
    >>> out0, out1 = model(t0, t1)
    >>>
    >>> # calculate loss
    >>> loss = loss_fn(out0, out1)
    ```

    forward(*z\_a: Tensor*, *z\_b: Tensor*) → Tensor[ï](#lightly.loss.barlow_twins_loss.BarlowTwinsLoss.forward "Permalink to this definition")
    :   Computes the Barlow Twins loss for the given projections.

        Parameters
        :   * **z\_a** â Output projections of the first set of transformed images.
            * **z\_b** â Output projections of the second set of transformed images.

        Returns
        :   Computed Barlow Twins Loss.

*class* lightly.loss.dcl\_loss.DCLLoss(*temperature: float = 0.1*, *weight\_fn: Optional[Callable[[Tensor, Tensor], Tensor]] = None*, *gather\_distributed: bool = False*)[ï](#lightly.loss.dcl_loss.DCLLoss "Permalink to this definition")
:   Implementation of the Decoupled Contrastive Learning Loss from Decoupled Contrastive Learning [0].

    This code implements Equation 6 in [0], including the sum over all images i
    and views k. The loss is reduced to a mean loss over the mini-batch.
    The implementation was inspired by [1].

    * [0] Chun-Hsiao Y. et. al., 2021, Decoupled Contrastive Learning <https://arxiv.org/abs/2110.06848>
    * [1] <https://github.com/raminnakhli/Decoupled-Contrastive-Learning>

    temperature[ï](#lightly.loss.dcl_loss.DCLLoss.temperature "Permalink to this definition")
    :   Similarities are scaled by inverse temperature.

    weight\_fn[ï](#lightly.loss.dcl_loss.DCLLoss.weight_fn "Permalink to this definition")
    :   Weighting function w from the paper. Scales the loss between the
        positive views (views from the same image). No weighting is performed
        if weight\_fn is None. The function must take the two input tensors
        passed to the forward call as input and return a weight tensor. The
        returned weight tensor must have the same length as the input tensors.

    gather\_distributed[ï](#lightly.loss.dcl_loss.DCLLoss.gather_distributed "Permalink to this definition")
    :   If True, negatives from all GPUs are gathered before the
        loss calculation.

    Examples

    ```
    >>> loss_fn = DCLLoss(temperature=0.07)
    >>>
    >>> # generate two random transforms of images
    >>> t0 = transforms(images)
    >>> t1 = transforms(images)
    >>>
    >>> # embed images using some model, for example SimCLR
    >>> out0 = model(t0)
    >>> out1 = model(t1)
    >>>
    >>> # calculate loss
    >>> loss = loss_fn(out0, out1)
    >>>
    >>> # you can also add a custom weighting function
    >>> weight_fn = lambda out0, out1: torch.sum((out0 - out1) ** 2, dim=1)
    >>> loss_fn = DCLLoss(weight_fn=weight_fn)
    ```

    forward(*out0: Tensor*, *out1: Tensor*) → Tensor[ï](#lightly.loss.dcl_loss.DCLLoss.forward "Permalink to this definition")
    :   Forward pass of the DCL loss.

        Parameters
        :   * **out0** â Output projections of the first set of transformed images.
              Shape: (batch\_size, embedding\_size)
            * **out1** â Output projections of the second set of transformed images.
              Shape: (batch\_size, embedding\_size)

        Returns
        :   Mean loss over the mini-batch.

*class* lightly.loss.dcl\_loss.DCLWLoss(*temperature: float = 0.1*, *sigma: float = 0.5*, *gather\_distributed: bool = False*)[ï](#lightly.loss.dcl_loss.DCLWLoss "Permalink to this definition")
:   Implementation of the Weighted Decoupled Contrastive Learning Loss from
    Decoupled Contrastive Learning [0].

    This code implements Equation 6 in [0] with a negative Mises-Fisher
    weighting function. The loss returns the mean over all images i and
    views k in the mini-batch. The implementation was inspired by [1].

    * [0] Chun-Hsiao Y. et. al., 2021, Decoupled Contrastive Learning <https://arxiv.org/abs/2110.06848>
    * [1] <https://github.com/raminnakhli/Decoupled-Contrastive-Learning>

    temperature[ï](#lightly.loss.dcl_loss.DCLWLoss.temperature "Permalink to this definition")
    :   Similarities are scaled by inverse temperature.

    sigma[ï](#lightly.loss.dcl_loss.DCLWLoss.sigma "Permalink to this definition")
    :   Similar to temperature but applies the inverse scaling in the
        weighting function.

    gather\_distributed[ï](#lightly.loss.dcl_loss.DCLWLoss.gather_distributed "Permalink to this definition")
    :   If True, negatives from all GPUs are gathered before the
        loss calculation.

    Examples

    ```
    >>> loss_fn = DCLWLoss(temperature=0.07)
    >>>
    >>> # generate two random transforms of images
    >>> t0 = transforms(images)
    >>> t1 = transforms(images)
    >>>
    >>> # embed images using some model, for example SimCLR
    >>> out0 = model(t0)
    >>> out1 = model(t1)
    >>>
    >>> # calculate loss
    >>> loss = loss_fn(out0, out1)
    ```

*class* lightly.loss.detcon\_loss.DetConBLoss(*temperature: float = 0.1*, *gather\_distributed: bool = True*)[ï](#lightly.loss.detcon_loss.DetConBLoss "Permalink to this definition")
:   Implementation of the DetConB loss. [0](#id5)

    The inputs are three-fold:

    * Two latent representations of the same batch under different views, as generated by BYOLâs [1](#id6) prediction branch and additional pooling over the regions of the segmentation.
    * Two latent representations of the same batch under different views, as generated by BYOLâs target branch and additional pooling over the regions of the segmentation.
    * Two integer masks that indicate the regions of the segmentation that were used for pooling.

    For calculating the contrastive loss, regions under the same mask in the same image
    (under a different view) are considered as positives and everything else as
    negatives. With \(v\_m\) and \(v\_{m'}'\) being the pooled feature maps under
    mask \(m\) and \(m'\) respectively, and additionally scaled to a norm of
    \(\frac{1}{\sqrt{\tau}}\), the formula for the contrastive loss is

    \[\mathcal{L} = \sum\_{m}\sum\_{m'} \mathbb{1}\_{m, m'} \left[ - \log \frac{\exp(v\_m \cdot v\_{m'}')}{\exp(v\_m \cdot v\_{m'}') + \sum\_{n}\exp (v\_m \cdot v\_{m'}')} \right]\]

    where \(\mathbb{1}\_{m, m'}\) is 1 if the masks are the same and 0 otherwise.
    Since \(v\_m\) and \(v\_{m'}'\) stem from different branches, the loss is
    symmetrized by also calculating the loss with the roles of the views reversed. [1](#id6)

    References

    [0](#id2)
    :   DetCon <https://arxiv.org/abs/2103.10957>

    1([1](#id3),[2](#id4))
    :   BYOL <https://arxiv.org/abs/2006.07733>

    temperature[ï](#lightly.loss.detcon_loss.DetConBLoss.temperature "Permalink to this definition")
    :   The temperature \(\tau\) in the contrastive loss.

    gather\_distributed[ï](#lightly.loss.detcon_loss.DetConBLoss.gather_distributed "Permalink to this definition")
    :   If True, the similarity matrix is gathered across all GPUs before the loss
        is calculated. Else, the loss is calculated on each GPU separately.

    forward(*pred\_view0: Tensor*, *pred\_view1: Tensor*, *target\_view0: Tensor*, *target\_view1: Tensor*, *mask\_view0: Tensor*, *mask\_view1: Tensor*) → Tensor[ï](#lightly.loss.detcon_loss.DetConBLoss.forward "Permalink to this definition")
    :   Calculate the contrastive loss under the same mask in the same image.

        The tensor shapes and value ranges are given by variables \(B, M, D, N\),
        where \(B\) is the batch size, \(M\) is the sampled number of image
        masks / regions, \(D\) is the embedding size and \(N\) is the total
        number of masks.

        Parameters
        :   * **pred\_view0** â Mask-pooled output of the prediction branch for the first view,
              a float tensor of shape \((B, M, D)\).
            * **pred\_view1** â Mask-pooled output of the prediction branch for the second view,
              a float tensor of shape \((B, M, D)\).
            * **target\_view0** â Mask-pooled output of the target branch for the first view,
              a float tensor of shape \((B, M, D)\).
            * **target\_view1** â Mask-pooled output of the target branch for the second view,
              a float tensor of shape \((B, M, D)\).
            * **mask\_view0** â Indices corresponding to the sampled masks for the first view,
              an integer tensor of shape \((B, M)\) with (possibly repeated)
              indices in the range \([0, N)\).
            * **mask\_view1** â Indices corresponding to the sampled masks for the second view,
              an integer tensor of shape (B, M) with (possibly repeated) indices in
              the range \([0, N)\).

        Returns
        :   A scalar float tensor containing the contrastive loss.

*class* lightly.loss.detcon\_loss.DetConSLoss(*temperature: float = 0.1*, *gather\_distributed: bool = True*)[ï](#lightly.loss.detcon_loss.DetConSLoss "Permalink to this definition")
:   Implementation of the DetConS loss. [2](#id9)

    The inputs are two-fold:

    * Two latent representations of the same batch under different views, as generated by SimCLR [3](#id10) and additional pooling over the regions of the segmentation.
    * Two integer masks that indicate the regions of the segmentation that were used for pooling.

    For calculating the contrastive loss, regions under the same mask in the same image
    (under a different view) are considered as positives and everything else as
    negatives. With \(v\_m\) and \(v\_{m'}'\) being the pooled feature maps under
    mask \(m\) and \(m'\) respectively, and additionally scaled to a norm of
    \(\frac{1}{\sqrt{\tau}}\), the formula for the contrastive loss is

    \[\mathcal{L} = \sum\_{m}\sum\_{m'} \mathbb{1}\_{m, m'} \left[ - \log \frac{\exp(v\_m \cdot v\_{m'}')}{\exp(v\_m \cdot v\_{m'}') + \sum\_{n}\exp (v\_m \cdot v\_{m'}')} \right]\]

    where \(\mathbb{1}\_{m, m'}\) is 1 if the masks are the same and 0 otherwise.

    References

    [2](#id7)
    :   DetCon <https://arxiv.org/abs/2103.10957>

    [3](#id8)
    :   SimCLR <https://arxiv.org/abs/2002.05709>

    temperature[ï](#lightly.loss.detcon_loss.DetConSLoss.temperature "Permalink to this definition")
    :   The temperature \(\tau\) in the contrastive loss.

    gather\_distributed[ï](#lightly.loss.detcon_loss.DetConSLoss.gather_distributed "Permalink to this definition")
    :   If True, the similarity matrix is gathered across all GPUs before the loss
        is calculated. Else, the loss is calculated on each GPU separately.

    forward(*view0: Tensor*, *view1: Tensor*, *mask\_view0: Tensor*, *mask\_view1: Tensor*) → Tensor[ï](#lightly.loss.detcon_loss.DetConSLoss.forward "Permalink to this definition")
    :   Calculate the contrastive loss under the same mask in the same image.

        The tensor shapes and value ranges are given by variables \(B, M, D, N\),
        where \(B\) is the batch size, \(M\) is the sampled number of image
        masks / regions, \(D\) is the embedding size and \(N\) is the total
        number of masks.

        Parameters
        :   * **view0** â Mask-pooled output for the first view, a float tensor of shape
              \((B, M, D)\).
            * **view1** â Mask-pooled output for the second view, a float tensor of shape
              \((B, M, D)\).
            * **mask\_view0** â Indices corresponding to the sampled masks for the first view,
              an integer tensor of shape \((B, M)\) with (possibly repeated)
              indices in the range \([0, N)\).
            * **mask\_view1** â Indices corresponding to the sampled masks for the second view,
              an integer tensor of shape (B, M) with (possibly repeated) indices in
              the range \([0, N)\).

        Returns
        :   A scalar float tensor containing the contrastive loss.

*class* lightly.loss.dino\_loss.DINOLoss(*output\_dim: int = 65536*, *warmup\_teacher\_temp: float = 0.04*, *teacher\_temp: float = 0.04*, *warmup\_teacher\_temp\_epochs: int = 30*, *student\_temp: float = 0.1*, *center\_momentum: float = 0.9*, *center\_mode: str = 'mean'*)[ï](#lightly.loss.dino_loss.DINOLoss "Permalink to this definition")
:   Implementation of the loss described in âEmerging Properties in
    Self-Supervised Vision Transformersâ. [0]

    This implementation follows the code published by the authors. [1]
    It supports global and local image crops. A linear warmup schedule for the
    teacher temperature is implemented to stabilize training at the beginning.
    Centering is applied to the teacher output to avoid model collapse.

    * [0]: DINO, 2021, <https://arxiv.org/abs/2104.14294>
    * [1]: <https://github.com/facebookresearch/dino>

    output\_dim[ï](#lightly.loss.dino_loss.DINOLoss.output_dim "Permalink to this definition")
    :   Dimension of the model output.

    teacher\_temp[ï](#lightly.loss.dino_loss.DINOLoss.teacher_temp "Permalink to this definition")
    :   Temperature parameter for the teacher network.

    student\_temp[ï](#lightly.loss.dino_loss.DINOLoss.student_temp "Permalink to this definition")
    :   Temperature parameter for the student network.

    center[ï](#lightly.loss.dino_loss.DINOLoss.center "Permalink to this definition")
    :   Center used for the teacher output. It is updated with a moving average
        during training.

    center\_momentum[ï](#lightly.loss.dino_loss.DINOLoss.center_momentum "Permalink to this definition")
    :   Momentum term for the center calculation.

    warmup\_teacher\_temp\_epochs[ï](#lightly.loss.dino_loss.DINOLoss.warmup_teacher_temp_epochs "Permalink to this definition")
    :   Number of epochs for the warmup phase of the teacher temperature (for backward compatibility).

    teacher\_temp\_schedule[ï](#lightly.loss.dino_loss.DINOLoss.teacher_temp_schedule "Permalink to this definition")
    :   A linear schedule for the teacher temperature during the warmup phase (for backward compatibility).

    Examples

    ```
    >>> # initialize loss function
    >>> loss_fn = DINOLoss(128)
    >>>
    >>> # generate two views of the images with a random transform
    >>> view0, view1 = transform(images), transform(images)
    >>>
    >>> # embed the views with a student and teacher model
    >>> teacher_out = [teacher(view0), teacher(view1)]
    >>> student_out = [student(view0), student(view1)]
    >>>
    >>> # calculate loss
    >>> loss = loss_fn(teacher_out, student_out)
    ```

    forward(*teacher\_out: list[torch.Tensor]*, *student\_out: list[torch.Tensor]*, *teacher\_temp: float | None = None*, *epoch: int | None = None*) → Tensor[ï](#lightly.loss.dino_loss.DINOLoss.forward "Permalink to this definition")
    :   Cross-entropy between softmax outputs of the teacher and student networks.

        Parameters
        :   * **teacher\_out** â List of tensors with shape (batch\_size, output\_dim) containing features
              from the teacher model. Each tensor must represent one view of the
              batch.
            * **student\_out** â List of tensors with shape (batch\_size, output\_dim) containing features
              from the student model. Each tensor must represent one view of the
              batch.
            * **teacher\_temp** â The temperature used for the teacher output. If None, the default
              temperature defined in \_\_init\_\_ is used.
            * **epoch** â The current epoch for backward compatibility.

        Returns
        :   The average cross-entropy loss.

    update\_center(*teacher\_out: Tensor*) → None[ï](#lightly.loss.dino_loss.DINOLoss.update_center "Permalink to this definition")
    :   Moving average update of the center used for the teacher output.

        Parameters
        :   **teacher\_out** â Tensor with shape (num\_views, batch\_size, output\_dim) containing
            features from the teacher model.

*class* lightly.loss.frossl\_loss.FroSSLLoss(*invariance\_weight: float = 1.0*)[ï](#lightly.loss.frossl_loss.FroSSLLoss "Permalink to this definition")
:   Implementation of the FroSSL loss [0].

    FroSSL is a self-supervised objective that combines a variance/redundancy
    regularization term with an invariance term. For every view it maximizes the
    entropy of the (trace-normalized) covariance matrix through its squared
    Frobenius norm, while an invariance term pulls the views towards their mean.
    The loss supports any number of views `V >= 2`.

    * [0] FroSSL: Frobenius Norm Minimization for Self-Supervised Learning, 2024,
      :   <https://arxiv.org/abs/2310.02903>

    invariance\_weight[ï](#lightly.loss.frossl_loss.FroSSLLoss.invariance_weight "Permalink to this definition")
    :   Scaling coefficient for the invariance term of the loss.

    Examples

    ```
    >>> # initialize loss function
    >>> loss_fn = FroSSLLoss()
    >>>
    >>> # generate two random transforms of images
    >>> t0 = transforms(images)
    >>> t1 = transforms(images)
    >>>
    >>> # feed through model
    >>> z0 = model(t0)
    >>> z1 = model(t1)
    >>>
    >>> # calculate loss
    >>> loss = loss_fn([z0, z1])
    ```

    forward(*z\_views: List[Tensor]*) → Tensor[ï](#lightly.loss.frossl_loss.FroSSLLoss.forward "Permalink to this definition")
    :   Computes the FroSSL loss from a list of projected views.

        Parameters
        :   **z\_views** â List of `V` tensors with shape `(batch_size, dim)`, one per view.

        Returns
        :   The computed FroSSL loss.

        Raises
        :   **ValueError** â If fewer than two views are provided.

*class* lightly.loss.hypersphere\_loss.HypersphereLoss(*t: float = 1.0*, *lam: float = 1.0*, *alpha: float = 2.0*)[ï](#lightly.loss.hypersphere_loss.HypersphereLoss "Permalink to this definition")
:   Implementation of the loss described in âUnderstanding Contrastive Representation Learning through
    Alignment and Uniformity on the Hypersphere.â [0]

    [0] Tongzhou Wang. et.al, 2020, â¦ <https://arxiv.org/abs/2005.10242>

    Note

    In order for this loss to function as advertised, an L1-normalization to the hypersphere is required.
    This loss function applies this L1-normalization internally in the loss layer.
    However, it is recommended that the same normalization is also applied in your architecture,
    considering that this L1-loss is also intended to be applied during inference.
    Perhaps there may be merit in leaving it out of the inference pathway, but this use has not been tested.

    Moreover it is recommended that the layers preceding this loss function are either a linear layer without activation,
    a batch-normalization layer, or both. The directly upstream architecture can have a large influence
    on the ability of this loss to achieve its stated aim of promoting uniformity on the hypersphere;
    and if by contrast the last layer going into the embedding is a RELU or similar nonlinearity,
    we may see that we will never get very close to achieving the goal of uniformity on the hypersphere,
    but will confine ourselves to the subspace of positive activations.
    Similar architectural considerations are relevant to most contrastive loss functions,
    but we call it out here explicitly.

    Examples

    ```
    >>> # initialize loss function
    >>> loss_fn = HypersphereLoss()
    >>>
    >>> # generate two random transforms of images
    >>> t0 = transforms(images)
    >>> t1 = transforms(images)
    >>>
    >>> # feed through SimSiam model
    >>> out0, out1 = model(t0, t1)
    >>>
    >>> # calculate loss
    >>> loss = loss_fn(out0, out1)
    ```

    forward(*z\_a: Tensor*, *z\_b: Tensor*) → Tensor[ï](#lightly.loss.hypersphere_loss.HypersphereLoss.forward "Permalink to this definition")
    :   Computes the Hypersphere loss, which combines alignment and uniformity loss terms.

        Parameters
        :   * **z\_a** â Tensor of shape (batch\_size, embedding\_dim) for the first set of embeddings.
            * **z\_b** â Tensor of shape (batch\_size, embedding\_dim) for the second set of embeddings.

        Returns
        :   The computed loss.

*class* lightly.loss.ibot\_loss.IBOTPatchLoss(*output\_dim: int = 65536*, *teacher\_temp: float = 0.04*, *student\_temp: float = 0.1*, *center\_mode: str = 'mean'*, *center\_momentum: float = 0.9*)[ï](#lightly.loss.ibot_loss.IBOTPatchLoss "Permalink to this definition")
:   Implementation of the iBOT patch loss [0] as used in DINOv2 [1].

    Implementation is based on [2].

    * [0]: iBOT, 2021, <https://arxiv.org/abs/2111.07832>
    * [1]: DINOv2, 2023, <https://arxiv.org/abs/2304.07193>
    * [2]: <https://github.com/facebookresearch/dinov2/blob/main/dinov2/loss/ibot_patch_loss.py>

    output\_dim[ï](#lightly.loss.ibot_loss.IBOTPatchLoss.output_dim "Permalink to this definition")
    :   Dimension of the model output.

    teacher\_temp[ï](#lightly.loss.ibot_loss.IBOTPatchLoss.teacher_temp "Permalink to this definition")
    :   Temperature for the teacher output.

    student\_temp[ï](#lightly.loss.ibot_loss.IBOTPatchLoss.student_temp "Permalink to this definition")
    :   Temperature for the student output.

    center\_mode[ï](#lightly.loss.ibot_loss.IBOTPatchLoss.center_mode "Permalink to this definition")
    :   Mode for center calculation. Only âmeanâ is supported.

    center\_momentum[ï](#lightly.loss.ibot_loss.IBOTPatchLoss.center_momentum "Permalink to this definition")
    :   Momentum term for the center update.

    forward(*teacher\_out: Tensor*, *student\_out: Tensor*, *mask: Tensor*, *teacher\_temp: float | None = None*) → Tensor[ï](#lightly.loss.ibot_loss.IBOTPatchLoss.forward "Permalink to this definition")
    :   Forward pass through the iBOT patch loss.

        Parameters
        :   * **teacher\_out** â Tensor with shape (batch\_size \* sequence\_length, embed\_dim) containing
              the teacher output of the masked tokens.
            * **student\_out** â Tensor with shape (batch\_size \* sequence\_length, embed\_dim) containing
              the student output of the masked tokens.
            * **mask** â Boolean tensor with shape (batch\_size, height, width) containing the
              token mask. Exactly batch\_size \* sequence\_length entries must be set to
              True in the mask.
            * **teacher\_temp** â The temperature used for the teacher output. If None, the default
              temperature defined in \_\_init\_\_ is used.

        Returns
        :   The loss value.

*class* lightly.loss.ibot\_loss.IBOTPlusPlusPatchLoss(*output\_dim: int = 65536*, *teacher\_temp: float = 0.04*, *student\_temp: float = 0.1*, *center\_mode: str = 'mean'*, *center\_momentum: float = 0.9*)[ï](#lightly.loss.ibot_loss.IBOTPlusPlusPatchLoss "Permalink to this definition")
:   Implementation of the iBOT++ patch loss from TIPSv2.

    iBOT++ extends the iBOT masked patch loss by applying patch-level
    self-distillation to all patch tokens, including visible tokens. This is
    useful for dense downstream tasks because all patch features are directly
    anchored to the teacher distribution.

    The loss expects full teacher and student patch logits with shape
    `(B, N, K)` where `B` is the batch size, `N` is the number of patch
    tokens, and `K` is the number of prototypes. Inputs with shape
    `(B * N, K)` are also supported when `mask` is provided to infer the
    batch size.

    Examples

    ```
    >>> criterion = IBOTPlusPlusPatchLoss(output_dim=8192)
    >>> teacher_out = torch.randn(8, 196, 8192)
    >>> student_out = torch.randn(8, 196, 8192)
    >>> loss = criterion(teacher_out=teacher_out, student_out=student_out)
    >>>
    >>> ssl_loss = torch.tensor(1.0)
    >>> loss = ssl_loss + 2.0 * criterion(teacher_out, student_out)
    ```

    References

    TIPSv2, 2026, <https://arxiv.org/abs/2604.12012>
    iBOT, 2021, <https://arxiv.org/abs/2111.07832>

    forward(*teacher\_out: Tensor*, *student\_out: Tensor*, *mask: torch.Tensor | None = None*, *teacher\_temp: float | None = None*, *visible\_loss\_weight: float = 1.0*) → Tensor[ï](#lightly.loss.ibot_loss.IBOTPlusPlusPatchLoss.forward "Permalink to this definition")
    :   Forward pass through the iBOT++ patch loss.

        When `mask` is provided, the per-token cross-entropy is split into a
        masked term and a visible term. The masked term is normalized by the
        number of masked tokens per image (matching the original iBOT masked
        image modeling signal), and the visible term is normalized by the number
        of visible tokens per image and scaled by `visible_loss_weight`:

        ```
        loss = mean_b(masked_b + visible_loss_weight * visible_b)
        ```

        Setting `visible_loss_weight=0` recovers the exact iBOT behavior, while
        `visible_loss_weight>0` adds the iBOT++ supervision on visible tokens
        without diluting the masked-token signal. When `mask` is `None` the
        loss falls back to a plain mean over all patch tokens.

        Parameters
        :   * **teacher\_out** â Tensor with shape `(B, N, K)` or `(B * N, K)` containing
              full patch logits from the teacher model.
            * **student\_out** â Tensor with the same shape as `teacher_out` containing full
              patch logits from the student model.
            * **mask** â Optional boolean tensor with shape `(B, H, W)` or `(B, N)`
              where `True` marks masked tokens. Used to weight masked vs.
              visible tokens, and required when `teacher_out` has rank 2 so
              that the batch size `B` can be inferred.
            * **teacher\_temp** â The temperature used for the teacher output. If None, the default
              temperature defined in `__init__` is used.
            * **visible\_loss\_weight** â Weight applied to the visible-token (unmasked) loss term. Only
              used when `mask` is provided. Defaults to `1.0`. Use `0.0`
              to recover the original iBOT masked-only behavior.

        Returns
        :   The loss value as a scalar tensor.

        Raises
        :   **ValueError** â If `teacher_out` and `student_out` shapes differ, if the
            input rank is not 2 or 3, if rank-2 inputs are given without a
            mask, or if the mask shape is incompatible with the input.

*class* lightly.loss.lejepa\_loss.SIGReg(*\**, *knots: int = 17*, *t\_max: float = 3.0*, *num\_vectors: int = 1024*, *gather\_distributed: bool = False*)[ï](#lightly.loss.lejepa_loss.SIGReg "Permalink to this definition")
:   Sketched Isotropic Gaussian Regularization for projected embeddings.

    SIGReg is the LeJEPA regularizer [0] that drives the empirical
    distribution of the projected embeddings toward an isotropic Gaussian.
    It draws random unit projection vectors (slices) and compares the
    empirical characteristic function of the sliced projections against
    the ideal Gaussian characteristic function via an Epps-Pulley integral
    over a frequency grid.

    * [0]: LeJEPA, 2025, <https://arxiv.org/abs/2511.08544>
    * [1]: <https://github.com/galilai-group/lejepa>

    num\_vectors[ï](#lightly.loss.lejepa_loss.SIGReg.num_vectors "Permalink to this definition")
    :   Number of random unit projection vectors (slices) drawn per
        forward pass.

    gather\_distributed[ï](#lightly.loss.lejepa_loss.SIGReg.gather_distributed "Permalink to this definition")
    :   If True, statistics are aggregated across distributed ranks so
        the regularization uses the global batch.

    t[ï](#lightly.loss.lejepa_loss.SIGReg.t "Permalink to this definition")
    :   Buffer of shape `(knots,)` containing the frequency grid
        (`linspace(0, t_max, knots)`).

    phi[ï](#lightly.loss.lejepa_loss.SIGReg.phi "Permalink to this definition")
    :   Buffer of shape `(knots,)` containing the target Gaussian
        characteristic function evaluated on the frequency grid
        (`exp(-t**2 / 2)`).

    weights[ï](#lightly.loss.lejepa_loss.SIGReg.weights "Permalink to this definition")
    :   Buffer of shape `(knots,)` containing the trapezoidal
        integration weights pre-multiplied by `phi`.

    Examples

    ```
    >>> # initialize the regularizer
    >>> sigreg = SIGReg()
    >>>
    >>> # apply a transform and feed through model
    >>> view = transform(images)
    >>> proj = model(view)  # shape (N, D)
    >>>
    >>> # compute the regularization loss
    >>> loss = sigreg(proj)
    ```

    forward(*proj: Tensor*) → Tensor[ï](#lightly.loss.lejepa_loss.SIGReg.forward "Permalink to this definition")
    :   Compute the SIGReg loss for a batch of projections.

        Parameters
        :   **proj** â Projected embeddings of shape (â¦, N, C).

*class* lightly.loss.lejepa\_loss.LeJEPALoss(*lambda\_param: float = 0.05*, *gather\_distributed: bool = False*, *sigreg\_knots: int = 17*, *sigreg\_t\_max: float = 3.0*, *sigreg\_num\_vectors: int = 1024*)[ï](#lightly.loss.lejepa_loss.LeJEPALoss "Permalink to this definition")
:   LeJEPA loss combining SIGReg regularization with view invariance.

    The loss is a convex combination of two terms:

    * `SIGReg(all_proj)` regularizes all projected embeddings (local and global) toward an
      isotropic Gaussian distribution.
    * `lejepa_invariance_loss(all_proj=all_proj, global_proj=global_proj)`
      pulls each view (local and global) toward the mean of the global views.

    The total loss is
    `lambda_param * SIGReg(all_proj) + (1 - lambda_param) * invariance(all_proj, global_proj)`.

    The default `lambda_param=0.05` matches the reference implementation
    [1]. The paper [0] explores values between 0.01 and 0.1.

    * [0]: LeJEPA, 2025, <https://arxiv.org/abs/2511.08544>
    * [1]: <https://github.com/galilai-group/lejepa>

    lambda\_param[ï](#lightly.loss.lejepa_loss.LeJEPALoss.lambda_param "Permalink to this definition")
    :   Weight for the SIGReg term in [0, 1]. The invariance term is
        weighted by (1 - lambda\_param).

    sigreg[ï](#lightly.loss.lejepa_loss.LeJEPALoss.sigreg "Permalink to this definition")
    :   The SIGReg regularization module instantiated with the supplied
        sigreg\_\* parameters.

    Examples

    ```
    >>> # initialize loss function
    >>> loss_fn = LeJEPALoss()
    >>>
    >>> # generate local and global views
    >>> local_views = [transform(images) for _ in range(n_local)]
    >>> global_views = [transform(images) for _ in range(n_global)]
    >>>
    >>> # project each view and stack to shape (V, N, D)
    >>> local_proj = torch.stack([model(v) for v in local_views])
    >>> global_proj = torch.stack([model(v) for v in global_views])
    >>>
    >>> # calculate loss
    >>> loss = loss_fn(local_proj=local_proj, global_proj=global_proj)
    ```

    forward(*\**, *local\_proj: Tensor*, *global\_proj: Tensor*) → Tensor[ï](#lightly.loss.lejepa_loss.LeJEPALoss.forward "Permalink to this definition")
    :   Compute the LeJEPA loss for a batch of multi-view projections.

        Parameters
        :   * **local\_proj** â Local-view projected embeddings of shape `(Vl, N, D)`.
            * **global\_proj** â Global-view projected embeddings of shape `(Vg, N, D)`.

        Raises
        :   **ValueError** â If the projections have invalid or mismatched shapes.

*class* lightly.loss.lewm\_loss.LeWMLoss(*lambda\_param: float = 0.1*, *normalize: bool = False*, *gather\_distributed: bool = False*, *sigreg\_knots: int = 17*, *sigreg\_t\_max: float = 3.0*, *sigreg\_num\_vectors: int = 1024*)[ï](#lightly.loss.lewm_loss.LeWMLoss "Permalink to this definition")
:   LeWM loss for end-to-end latent world models.

    The loss has two terms:

    * A next-embedding prediction loss between the predicted embeddings and
      the embeddings of the observed next frames.
    * [`SIGReg`](#lightly.loss.lejepa_loss.SIGReg "lightly.loss.lejepa_loss.SIGReg"), which drives the distribution
      of the frame embeddings toward an isotropic Gaussian.

    In LeWM, SIGReg is what keeps the encoder from collapsing, so LeWM needs no
    stop-gradient, no teacher network and no exponential moving average, and
    the encoder can be trained from pixels together with the predictor.

    The total loss is `prediction + lambda_param * SIGReg(embeddings)`.

    Warning

    LeWM is experimental. Its API may change in a minor release.

    Reference:
    :   LeWorldModel, 2026, <https://arxiv.org/abs/2603.19312>

    lambda\_param[ï](#lightly.loss.lewm_loss.LeWMLoss.lambda_param "Permalink to this definition")
    :   Weight of the SIGReg term.

    normalize[ï](#lightly.loss.lewm_loss.LeWMLoss.normalize "Permalink to this definition")
    :   Whether the prediction loss normalizes its inputs.

    sigreg[ï](#lightly.loss.lewm_loss.LeWMLoss.sigreg "Permalink to this definition")
    :   The SIGReg regularizer.

    Examples

    ```
    >>> criterion = LeWMLoss()
    >>>
    >>> # emb has shape (B, T, D), predicted has shape (B, T - 1, D)
    >>> emb = model.encode(frames)
    >>> predicted = model.predict(emb[:, :-1], actions[:, :-1])
    >>>
    >>> loss = criterion(predicted=predicted, target=emb[:, 1:], embeddings=emb)
    ```

    forward(*\**, *predicted: Tensor*, *target: Tensor*, *embeddings: Tensor*) → Tensor[ï](#lightly.loss.lewm_loss.LeWMLoss.forward "Permalink to this definition")
    :   Compute the LeWM loss.

        Parameters
        :   * **predicted** â Predicted next-frame embeddings of shape `(B, T, D)`.
            * **target** â Observed next-frame embeddings with the same shape as
              `predicted`.
            * **embeddings** â All frame embeddings of the clip, of shape `(B, T, D)`, with
              the batch first.

        Returns
        :   Scalar loss.

*class* lightly.loss.koleo\_loss.KoLeoLoss(*p: float = 2*, *eps: float = 1e-08*)[ï](#lightly.loss.koleo_loss.KoLeoLoss "Permalink to this definition")
:   KoLeo loss based on [0].

    KoLeo loss is a regularizer that encourages a uniform span of the features in a
    batch by penalizing the distance between the features and their nearest
    neighbors.

    Implementation is based on [1].

    * [0]: Spreading vectors for similarity search, 2019, <https://arxiv.org/abs/1806.03198>
    * [1]: <https://github.com/facebookresearch/dinov2/blob/main/dinov2/loss/koleo_loss.py>

    p[ï](#lightly.loss.koleo_loss.KoLeoLoss.p "Permalink to this definition")
    :   The norm degree for pairwise distance calculation.

    eps[ï](#lightly.loss.koleo_loss.KoLeoLoss.eps "Permalink to this definition")
    :   Small value to avoid division by zero.

    forward(*x: Tensor*) → Tensor[ï](#lightly.loss.koleo_loss.KoLeoLoss.forward "Permalink to this definition")
    :   Forward pass through KoLeo Loss.

        Parameters
        :   **x** â Tensor with shape (batch\_size, embedding\_size).

        Returns
        :   Loss value.

*class* lightly.loss.memory\_bank.MemoryBankModule(*size: Union[int, Sequence[int]]*, *gather\_distributed: bool = False*, *feature\_dim\_first: bool = True*)[ï](#lightly.loss.memory_bank.MemoryBankModule "Permalink to this definition")
:   Memory bank implementation

    This is a parent class to all loss functions implemented by the lightly
    Python package. This way, any loss can be used with a memory bank if
    desired.

    size[ï](#lightly.loss.memory_bank.MemoryBankModule.size "Permalink to this definition")
    :   Size of the memory bank as (num\_features, dim) tuple. If num\_features is 0
        then the memory bank is disabled. Pass 0 to disable the memory bank; any
        other bare integer is rejected because the feature dimension is required
        and cannot be guessed.

    gather\_distributed[ï](#lightly.loss.memory_bank.MemoryBankModule.gather_distributed "Permalink to this definition")
    :   If True then negatives from all gpus are gathered before the memory bank
        is updated. This results in more frequent updates of the memory bank and
        keeps the memory bank contents independent of the number of gpus. But it has
        the drawback that synchronization between processes is required and
        diversity of the memory bank content is reduced.

    feature\_dim\_first[ï](#lightly.loss.memory_bank.MemoryBankModule.feature_dim_first "Permalink to this definition")
    :   If True, the memory bank returns features with shape (dim, num\_features).
        If False, the memory bank returns features with shape (num\_features, dim).

    Examples

    ```
    >>> class MyLossFunction(MemoryBankModule):
    >>>
    >>>     def __init__(self, memory_bank_size: Tuple[int, int] = (2 ** 16, 128)):
    >>>         super().__init__(memory_bank_size)
    >>>
    >>>     def forward(self, output: Tensor, labels: Optional[Tensor] = None):
    >>>         output, negatives = super().forward(output)
    >>>
    >>>         if negatives is not None:
    >>>             pass  # evaluate loss with negative samples
    >>>         else:
    >>>             pass  # evaluate loss without negative samples
    ```

    forward(*output: Tensor*, *labels: Optional[Tensor] = None*, *update: bool = False*) → Tuple[Tensor, Optional[Tensor]][ï](#lightly.loss.memory_bank.MemoryBankModule.forward "Permalink to this definition")
    :   Query memory bank for additional negative samples

        Parameters
        :   * **output** â The output of the model.
            * **labels** â Should always be None, will be ignored.
            * **update** â If True, the memory bank will be updated with the current output.

        Returns
        :   The output if the memory bank is of size 0, otherwise the output
            and the entries from the memory bank. Entries from the memory bank have
            shape (dim, num\_features) if feature\_dim\_first is True and
            (num\_features, dim) otherwise.

*class* lightly.loss.mmcr\_loss.MMCRLoss(*lmda: float = 0.005*)[ï](#lightly.loss.mmcr_loss.MMCRLoss "Permalink to this definition")
:   Implementation of the loss function from MMCR [0] using Manifold Capacity.
    All hyperparameters are set to the default values from the paper for ImageNet.

    * [0]: Efficient Coding of Natural Images using Maximum Manifold Capacity
      :   Representations, 2023, <https://arxiv.org/pdf/2303.03307.pdf>

    Examples

    ```
    >>> # initialize loss function
    >>> loss_fn = MMCRLoss()
    >>> transform = MMCRTransform(k=2)
    >>>
    >>> # transform images, then feed through encoder and projector
    >>> x = transform(x)
    >>> online = online_network(x)
    >>> momentum = momentum_network(x)
    >>>
    >>> # calculate loss
    >>> loss = loss_fn(online, momentum)
    ```

    forward(*online: Tensor*, *momentum: Tensor*) → Tensor[ï](#lightly.loss.mmcr_loss.MMCRLoss.forward "Permalink to this definition")
    :   Computes the MMCR loss for the online and momentum network outputs.

        Parameters
        :   * **online** â Output of the online network for the current batch. Expected to be
              of shape (batch\_size, k, embedding\_size), where k represents the
              number of randomly augmented views for each sample.
            * **momentum** â Output of the momentum network for the current batch. Expected to be
              of shape (batch\_size, k, embedding\_size), where k represents the
              number of randomly augmented views for each sample.

        Returns
        :   The computed loss value.

*class* lightly.loss.msn\_loss.MSNLoss(*temperature: float = 0.1*, *sinkhorn\_iterations: int = 3*, *regularization\_weight: float = 1.0*, *gather\_distributed: bool = False*)[ï](#lightly.loss.msn_loss.MSNLoss "Permalink to this definition")
:   Implementation of the loss function from MSN [0].

    Code inspired by [1].

    * [0]: Masked Siamese Networks, 2022, <https://arxiv.org/abs/2204.07141>
    * [1]: <https://github.com/facebookresearch/msn>

    temperature[ï](#lightly.loss.msn_loss.MSNLoss.temperature "Permalink to this definition")
    :   Similarities between anchors and targets are scaled by the inverse of
        the temperature. Must be in (0, inf).

    sinkhorn\_iterations[ï](#lightly.loss.msn_loss.MSNLoss.sinkhorn_iterations "Permalink to this definition")
    :   Number of sinkhorn normalization iterations on the targets.

    regularization\_weight[ï](#lightly.loss.msn_loss.MSNLoss.regularization_weight "Permalink to this definition")
    :   Weight factor lambda by which the regularization loss is scaled. Set to 0
        to disable regularization.

    gather\_distributed[ï](#lightly.loss.msn_loss.MSNLoss.gather_distributed "Permalink to this definition")
    :   If True, then target probabilities are gathered from all GPUs.

    Examples

    ```
    >>> # initialize loss function
    >>> loss_fn = MSNLoss()
    >>>
    >>> # generate anchors and targets of images
    >>> anchors = transforms(images)
    >>> targets = transforms(images)
    >>>
    >>> # feed through MSN model
    >>> anchors_out = model(anchors)
    >>> targets_out = model.target(targets)
    >>>
    >>> # calculate loss
    >>> loss = loss_fn(anchors_out, targets_out, prototypes=model.prototypes)
    ```

    forward(*anchors: Tensor*, *targets: Tensor*, *prototypes: Tensor*, *target\_sharpen\_temperature: float = 0.25*) → Tensor[ï](#lightly.loss.msn_loss.MSNLoss.forward "Permalink to this definition")
    :   Computes the MSN loss for a set of anchors, targets, and prototypes.

        Parameters
        :   * **anchors** â Tensor with shape (batch\_size \* anchor\_views, dim).
            * **targets** â Tensor with shape (batch\_size, dim).
            * **prototypes** â Tensor with shape (num\_prototypes, dim).
            * **target\_sharpen\_temperature** â Temperature used to sharpen the target probabilities.

        Returns
        :   Mean loss over all anchors.

    regularization\_loss(*mean\_anchor\_probs: Tensor*) → Tensor[ï](#lightly.loss.msn_loss.MSNLoss.regularization_loss "Permalink to this definition")
    :   Calculates mean entropy regularization loss.

        Parameters
        :   **mean\_anchor\_probs** â The mean anchor probabilities.

        Returns
        :   The calculated regularization loss.

*class* lightly.loss.negative\_cosine\_similarity.NegativeCosineSimilarity(*dim: int = 1*, *eps: float = 1e-08*)[ï](#lightly.loss.negative_cosine_similarity.NegativeCosineSimilarity "Permalink to this definition")
:   Implementation of the Negative Cosine Simililarity used in the SimSiam[0] paper.

    * [0] SimSiam, 2020, <https://arxiv.org/abs/2011.10566>

    Examples

    ```
    >>> # initialize loss function
    >>> loss_fn = NegativeCosineSimilarity()
    >>>
    >>> # generate two representation tensors
    >>> # with batch size 10 and dimension 128
    >>> x0 = torch.randn(10, 128)
    >>> x1 = torch.randn(10, 128)
    >>>
    >>> # calculate loss
    >>> loss = loss_fn(x0, x1)
    ```

    forward(*x0: Tensor*, *x1: Tensor*) → Tensor[ï](#lightly.loss.negative_cosine_similarity.NegativeCosineSimilarity.forward "Permalink to this definition")
    :   Computes the negative cosine similarity between two tensors.

        Parameters
        :   * **x0** â First input tensor.
            * **x1** â Second input tensor.

        Returns
        :   The mean negative cosine similarity.

*class* lightly.loss.ntx\_ent\_loss.NTXentLoss(*temperature: float = 0.5*, *memory\_bank\_size: Union[int, Sequence[int]] = 0*, *gather\_distributed: bool = False*)[ï](#lightly.loss.ntx_ent_loss.NTXentLoss "Permalink to this definition")
:   Implementation of the Contrastive Cross Entropy Loss.

    This implementation follows the SimCLR[0] paper. If you enable the memory
    bank by setting the memory\_bank\_size value > 0 the loss behaves like
    the one described in the MoCo[1] paper.

    * [0] SimCLR, 2020, <https://arxiv.org/abs/2002.05709>
    * [1] MoCo, 2020, <https://arxiv.org/abs/1911.05722>

    temperature[ï](#lightly.loss.ntx_ent_loss.NTXentLoss.temperature "Permalink to this definition")
    :   Scale logits by the inverse of the temperature.

    memory\_bank\_size[ï](#lightly.loss.ntx_ent_loss.NTXentLoss.memory_bank_size "Permalink to this definition")
    :   Size of the memory bank as (num\_features, dim) tuple. num\_features are the
        number of negative samples stored in the memory bank. If num\_features is 0,
        the memory bank is disabled. Use 0 for SimCLR. For MoCo we typically use
        numbers like 4096 or 65536.

    gather\_distributed[ï](#lightly.loss.ntx_ent_loss.NTXentLoss.gather_distributed "Permalink to this definition")
    :   If True then negatives from all GPUs are gathered before the
        loss calculation. If a memory bank is used and gather\_distributed is True,
        then tensors from all gpus are gathered before the memory bank is updated.

    Raises
    :   **ValueError** â If abs(temperature) < 1e-8 to prevent divide by zero.

    Examples

    ```
    >>> # initialize loss function without memory bank
    >>> loss_fn = NTXentLoss(memory_bank_size=0)
    >>>
    >>> # generate two random transforms of images
    >>> t0 = transforms(images)
    >>> t1 = transforms(images)
    >>>
    >>> # feed through SimCLR or MoCo model
    >>> out0, out1 = model(t0), model(t1)
    >>>
    >>> # calculate loss
    >>> loss = loss_fn(out0, out1)
    ```

    forward(*out0: Tensor*, *out1: Tensor*) → Tensor[ï](#lightly.loss.ntx_ent_loss.NTXentLoss.forward "Permalink to this definition")
    :   Forward pass through Contrastive Cross-Entropy Loss.

        If used with a memory bank, the samples from the memory bank are used
        as negative examples. Otherwise, within-batch samples are used as
        negative samples.

        Parameters
        :   * **out0** â Output projections of the first set of transformed images.
              Shape: (batch\_size, embedding\_size)
            * **out1** â Output projections of the second set of transformed images.
              Shape: (batch\_size, embedding\_size)

        Returns
        :   Contrastive Cross Entropy Loss value.

*class* lightly.loss.patch\_kernel\_alignment\_loss.PatchKernelAlignmentLoss(*max\_tokens: int | None = None*)[ï](#lightly.loss.patch_kernel_alignment_loss.PatchKernelAlignmentLoss "Permalink to this definition")
:   Patch kernel alignment loss for dense self-supervised learning.

    Aligns the *relational* structure of student and teacher dense features
    rather than asking for exact patch correspondence. For each image it builds
    the pairwise linear kernels of the student and teacher tokens and maximizes
    their Centered Kernel Alignment (CKA):

    > K\_s = Z\_s Z\_s^T, K\_t = Z\_t Z\_t^T
    > CKA = <H K\_s H, H K\_t H>\_F / (||H K\_s H||\_F \* ||H K\_t H||\_F)
    > L = 1 - CKA

    where `H = I - (1/N) 11^T` is the centering matrix. CKA is invariant to
    isotropic scaling and orthogonal transforms of the features, so the loss
    captures region grouping and object-level organization without requiring
    nearest-neighbour sorting, clustering, prototypes, or geometric patch
    identity. This makes it well suited to detection and segmentation.

    The loss is model-agnostic: it operates on dense features `(B, N, D)`
    where `N` is the number of ViT patch tokens (ConvNet features must be
    flattened to `(B, N, D)` by the caller). Teacher features are detached
    internally. Geometry/ROI alignment for a cross-view variant is the callerâs
    responsibility; the loss receives already aligned dense features.

    Reference:
    :   * [0]: Patch-Level Kernel Alignment for Dense Self-Supervised Learning
          (PaKa), 2025, <https://arxiv.org/abs/2509.05606>

    Parameters
    :   **max\_tokens** â If not None and `N > max_tokens`, randomly subsample
        `max_tokens` tokens per image (preferring valid ones) before
        forming the kernel, to bound the `O(B N^2 D)` cost.

    Example (same view, e.g. iBOT-style masking):
    :   ```
        >>> criterion = PatchKernelAlignmentLoss(max_tokens=512)
        >>> loss = criterion(
        ...     student_features=student_features,  # (B, N, D)
        ...     teacher_features=teacher_features,  # (B, N, D)
        ... )
        ```

    Example (cross view, student and teacher see different crops):
    :   ```
        >>> from lightly.loss import roi_resample_to_grid
        >>> # Reshape patch tokens back to the (B, C, H, W) patch grid per view.
        >>> student_map = student_tokens.transpose(1, 2).reshape(B, C, H, W)
        >>> teacher_map = teacher_tokens.transpose(1, 2).reshape(B, C, H, W)
        >>> # Resample the shared region of both crops onto a common 7x7 grid so
        >>> # token i refers to the same location in both views.
        >>> student = roi_resample_to_grid(student_map, student_boxes, 7, 7)
        >>> teacher = roi_resample_to_grid(teacher_map, teacher_boxes, 7, 7)
        >>> loss = PatchKernelAlignmentLoss()(student, teacher)  # (B, 49, C)
        ```

    forward(*student\_features: Tensor*, *teacher\_features: Tensor*, *mask: torch.Tensor | None = None*) → Tensor[ï](#lightly.loss.patch_kernel_alignment_loss.PatchKernelAlignmentLoss.forward "Permalink to this definition")
    :   Computes the patch kernel alignment loss.

        Parameters
        :   * **student\_features** â Student dense features with shape `(B, N, D)`.
            * **teacher\_features** â Teacher dense features with shape `(B, N, D)`. Detached
              internally.
            * **mask** â Optional boolean tensor `(B, N)` where `True` marks tokens
              to ignore. Images with fewer than two valid tokens do not
              contribute to the loss.

        Returns
        :   The mean loss over images with enough valid tokens, as a scalar
            tensor. A differentiable zero is returned if no image qualifies.

        Raises
        :   **ValueError** â If any input has an invalid shape or dtype.

*class* lightly.loss.pmsn\_loss.PMSNLoss(*temperature: float = 0.1*, *sinkhorn\_iterations: int = 3*, *regularization\_weight: float = 1*, *power\_law\_exponent: float = 0.25*, *gather\_distributed: bool = False*)[ï](#lightly.loss.pmsn_loss.PMSNLoss "Permalink to this definition")
:   Implementation of the loss function from PMSN [0] using a power law target
    distribution.

    * [0]: Prior Matching for Siamese Networks, 2022, <https://arxiv.org/abs/2210.07277>

    temperature[ï](#lightly.loss.pmsn_loss.PMSNLoss.temperature "Permalink to this definition")
    :   Similarities between anchors and targets are scaled by the inverse of
        the temperature. Must be in (0, inf).

    sinkhorn\_iterations[ï](#lightly.loss.pmsn_loss.PMSNLoss.sinkhorn_iterations "Permalink to this definition")
    :   Number of sinkhorn normalization iterations on the targets.

    regularization\_weight[ï](#lightly.loss.pmsn_loss.PMSNLoss.regularization_weight "Permalink to this definition")
    :   Weight factor lambda by which the regularization loss is scaled. Set to 0
        to disable regularization.

    power\_law\_exponent[ï](#lightly.loss.pmsn_loss.PMSNLoss.power_law_exponent "Permalink to this definition")
    :   Exponent for power law distribution. Entry k of the distribution is
        proportional to (1 / k) ^ power\_law\_exponent, with k ranging from 1 to dim + 1.

    gather\_distributed[ï](#lightly.loss.pmsn_loss.PMSNLoss.gather_distributed "Permalink to this definition")
    :   If True, then target probabilities are gathered from all GPUs.

    Examples

    ```
    >>> # initialize loss function
    >>> loss_fn = PMSNLoss()
    >>>
    >>> # generate anchors and targets of images
    >>> anchors = transforms(images)
    >>> targets = transforms(images)
    >>>
    >>> # feed through PMSN model
    >>> anchors_out = model(anchors)
    >>> targets_out = model.target(targets)
    >>>
    >>> # calculate loss
    >>> loss = loss_fn(anchors_out, targets_out, prototypes=model.prototypes)
    ```

    regularization\_loss(*mean\_anchor\_probs: Tensor*) → Tensor[ï](#lightly.loss.pmsn_loss.PMSNLoss.regularization_loss "Permalink to this definition")
    :   Calculates the regularization loss with a power law target distribution.

        Parameters
        :   **mean\_anchor\_probs** â The mean anchor probabilities.

        Returns
        :   The calculated regularization loss.

*class* lightly.loss.pmsn\_loss.PMSNCustomLoss(*target\_distribution: Callable[[Tensor], Tensor]*, *temperature: float = 0.1*, *sinkhorn\_iterations: int = 3*, *regularization\_weight: float = 1*, *gather\_distributed: bool = False*)[ï](#lightly.loss.pmsn_loss.PMSNCustomLoss "Permalink to this definition")
:   Implementation of the loss function from PMSN [0] with a custom target
    distribution.

    * [0]: Prior Matching for Siamese Networks, 2022, <https://arxiv.org/abs/2210.07277>

    target\_distribution[ï](#lightly.loss.pmsn_loss.PMSNCustomLoss.target_distribution "Permalink to this definition")
    :   A function that takes the mean anchor probabilities tensor with shape (dim,)
        as input and returns a target probability distribution tensor with the same
        shape. The returned distribution should sum up to one. The final
        regularization loss is calculated as KL(mean\_anchor\_probs, target\_dist)
        where KL is the Kullback-Leibler divergence.

    temperature[ï](#lightly.loss.pmsn_loss.PMSNCustomLoss.temperature "Permalink to this definition")
    :   Similarities between anchors and targets are scaled by the inverse of
        the temperature. Must be in (0, inf).

    sinkhorn\_iterations[ï](#lightly.loss.pmsn_loss.PMSNCustomLoss.sinkhorn_iterations "Permalink to this definition")
    :   Number of sinkhorn normalization iterations on the targets.

    regularization\_weight[ï](#lightly.loss.pmsn_loss.PMSNCustomLoss.regularization_weight "Permalink to this definition")
    :   Weight factor lambda by which the regularization loss is scaled. Set to 0
        to disable regularization.

    gather\_distributed[ï](#lightly.loss.pmsn_loss.PMSNCustomLoss.gather_distributed "Permalink to this definition")
    :   If True, then target probabilities are gathered from all GPUs.

    Examples

    ```
    >>> # define custom target distribution
    >>> def my_uniform_distribution(mean_anchor_probabilities: Tensor) -> Tensor:
    >>>     dim = mean_anchor_probabilities.shape[0]
    >>>     return mean_anchor_probabilities.new_ones(dim) / dim
    >>>
    >>> # initialize loss function
    >>> loss_fn = PMSNCustomLoss(target_distribution=my_uniform_distribution)
    >>>
    >>> # generate anchors and targets of images
    >>> anchors = transforms(images)
    >>> targets = transforms(images)
    >>>
    >>> # feed through PMSN model
    >>> anchors_out = model(anchors)
    >>> targets_out = model.target(targets)
    >>>
    >>> # calculate loss
    >>> loss = loss_fn(anchors_out, targets_out, prototypes=model.prototypes)
    ```

    regularization\_loss(*mean\_anchor\_probs: Tensor*) → Tensor[ï](#lightly.loss.pmsn_loss.PMSNCustomLoss.regularization_loss "Permalink to this definition")
    :   Calculates regularization loss with a custom target distribution.

        Parameters
        :   **mean\_anchor\_probs** â The mean anchor probabilities.

        Returns
        :   The calculated regularization loss.

*class* lightly.loss.regularizer.co2.CO2Regularizer(*alpha: float = 1*, *t\_consistency: float = 0.05*, *memory\_bank\_size: Union[int, Sequence[int]] = 0*)[ï](#lightly.loss.regularizer.co2.CO2Regularizer "Permalink to this definition")
:   Implementation of the CO2 regularizer [0] for self-supervised learning.

    * [0] CO2, 2021, <https://arxiv.org/abs/2010.02217>

    alpha[ï](#lightly.loss.regularizer.co2.CO2Regularizer.alpha "Permalink to this definition")
    :   Weight of the regularization term.

    t\_consistency[ï](#lightly.loss.regularizer.co2.CO2Regularizer.t_consistency "Permalink to this definition")
    :   Temperature used during softmax calculations.

    memory\_bank\_size[ï](#lightly.loss.regularizer.co2.CO2Regularizer.memory_bank_size "Permalink to this definition")
    :   Size of the memory bank as (num\_features, dim) tuple. num\_features is the
        number of negatives stored in the bank. If set to 0, the memory bank is
        disabled.

    Examples

    ```
    >>> # initialize loss function for MoCo
    >>> loss_fn = NTXentLoss(memory_bank_size=(4096, 128))
    >>>
    >>> # initialize CO2 regularizer
    >>> co2 = CO2Regularizer(alpha=1.0, memory_bank_size=(4096, 128))
    >>>
    >>> # generate two random transforms of images
    >>> t0 = transforms(images)
    >>> t1 = transforms(images)
    >>>
    >>> # feed through the MoCo model
    >>> out0, out1 = model(t0, t1)
    >>>
    >>> # calculate loss and apply regularizer
    >>> loss = loss_fn(out0, out1) + co2(out0, out1)
    ```

    forward(*out0: Tensor*, *out1: Tensor*) → Tensor[ï](#lightly.loss.regularizer.co2.CO2Regularizer.forward "Permalink to this definition")
    :   Computes the CO2 regularization term for two model outputs.

        Parameters
        :   * **out0** â Output projections of the first set of transformed images.
            * **out1** â Output projections of the second set of transformed images.

        Returns
        :   The regularization term multiplied by the weight factor alpha.

*class* lightly.loss.regularizer.dse.DSERegularizer(*weight: float = 1.0*, *normalize: bool = True*, *local\_clusters: int = 3*, *global\_clusters: int = 24*, *max\_kmeans\_iters: int = 20*, *tol: float = 0.0001*)[ï](#lightly.loss.regularizer.dse.DSERegularizer "Permalink to this definition")
:   Dense Structure Estimator regularizer for dense representations.

    This experimental regularizer is based on the training regularizer variant from âExploring
    Structural Degradation in Dense Representations for Self-supervised
    Learningâ, 2025, <https://arxiv.org/abs/2510.17299>.

    The regularizer expects dense representations of shape `(B, N, D)`, where
    `B` is the batch size, `N` is the number of dense locations such as
    patches or spatial positions, and `D` is the feature dimension. Higher DSE
    values indicate better dense structure, so this module returns
    `-weight * dse` and can be added to an existing SSL loss.

    Examples

    ```
    >>> regularizer = DSERegularizer(weight=0.1)
    >>> ssl_loss = torch.tensor(1.0)
    >>>
    >>> # Transformer output: patch_tokens has shape (B, N, D).
    >>> patch_tokens = torch.randn(8, 196, 384)
    >>> loss = ssl_loss + regularizer(patch_tokens)
    >>>
    >>> # Convolutional output: features has shape (B, C, H, W).
    >>> features = torch.randn(8, 384, 14, 14)
    >>> dense_features = features.flatten(2).transpose(1, 2)
    >>> loss = ssl_loss + regularizer(dense_features)
    ```

    weight[ï](#lightly.loss.regularizer.dse.DSERegularizer.weight "Permalink to this definition")
    :   Weight of the regularization term.

    normalize[ï](#lightly.loss.regularizer.dse.DSERegularizer.normalize "Permalink to this definition")
    :   If True, L2-normalize representations along the feature dimension.

    local\_clusters[ï](#lightly.loss.regularizer.dse.DSERegularizer.local_clusters "Permalink to this definition")
    :   Number of clusters for patches within each image.

    global\_clusters[ï](#lightly.loss.regularizer.dse.DSERegularizer.global_clusters "Permalink to this definition")
    :   Number of clusters for patches across image groups.

    max\_kmeans\_iters[ï](#lightly.loss.regularizer.dse.DSERegularizer.max_kmeans_iters "Permalink to this definition")
    :   Maximum number of k-means iterations.

    tol[ï](#lightly.loss.regularizer.dse.DSERegularizer.tol "Permalink to this definition")
    :   Early stopping threshold for centroid shift in k-means.

    forward(*representations: Tensor*) → Tensor[ï](#lightly.loss.regularizer.dse.DSERegularizer.forward "Permalink to this definition")
    :   Computes the DSE regularization loss.

        Parameters
        :   **representations** â Dense representations of shape `(B, N, D)`.

        Returns
        :   Scalar DSE regularization loss.

*class* lightly.loss.swav\_loss.SwaVLoss(*temperature: float = 0.1*, *sinkhorn\_iterations: int = 3*, *sinkhorn\_epsilon: float = 0.05*, *sinkhorn\_gather\_distributed: bool = False*)[ï](#lightly.loss.swav_loss.SwaVLoss "Permalink to this definition")
:   Implementation of the SwaV loss.

    temperature[ï](#lightly.loss.swav_loss.SwaVLoss.temperature "Permalink to this definition")
    :   Temperature parameter used for cross entropy calculations.

    sinkhorn\_iterations[ï](#lightly.loss.swav_loss.SwaVLoss.sinkhorn_iterations "Permalink to this definition")
    :   Number of iterations of the sinkhorn algorithm.

    sinkhorn\_epsilon[ï](#lightly.loss.swav_loss.SwaVLoss.sinkhorn_epsilon "Permalink to this definition")
    :   Temperature parameter used in the sinkhorn algorithm.

    sinkhorn\_gather\_distributed[ï](#lightly.loss.swav_loss.SwaVLoss.sinkhorn_gather_distributed "Permalink to this definition")
    :   If True, features from all GPUs are gathered to calculate the
        soft codes in the sinkhorn algorithm.

    forward(*high\_resolution\_outputs: List[Tensor]*, *low\_resolution\_outputs: List[Tensor]*, *queue\_outputs: Optional[List[Tensor]] = None*) → Tensor[ï](#lightly.loss.swav_loss.SwaVLoss.forward "Permalink to this definition")
    :   Computes the SwaV loss for a set of high and low resolution outputs.

        * [0]: SwaV, 2020, <https://arxiv.org/abs/2006.09882>

        Parameters
        :   * **high\_resolution\_outputs** â List of similarities of features and SwaV prototypes for the
              high resolution crops.
            * **low\_resolution\_outputs** â List of similarities of features and SwaV prototypes for the
              low resolution crops.
            * **queue\_outputs** â List of similarities of features and SwaV prototypes for the
              queue of high resolution crops from previous batches.

        Returns
        :   Swapping assignments between views loss (SwaV) as described in [0].

    subloss(*z: Tensor*, *q: Tensor*) → Tensor[ï](#lightly.loss.swav_loss.SwaVLoss.subloss "Permalink to this definition")
    :   Calculates the cross entropy for the SwaV prediction problem.

        Parameters
        :   * **z** â Similarity of the features and the SwaV prototypes.
            * **q** â Codes obtained from Sinkhorn iterations.

        Returns
        :   Cross entropy between predictions z and codes q.

*class* lightly.loss.tico\_loss.TiCoLoss(*beta: float = 0.9*, *rho: float = 8.0*, *gather\_distributed: bool = False*)[ï](#lightly.loss.tico_loss.TiCoLoss "Permalink to this definition")
:   Implementation of the Tico Loss from Tico[0] paper.

    This implementation takes inspiration from the code published
    by sayannag using Lightly. [1]

    * [0] Jiachen Zhu et. al, 2022, Ticoâ¦ <https://arxiv.org/abs/2206.10698>
    * [1] <https://github.com/sayannag/TiCo-pytorch>

    Args[ï](#lightly.loss.tico_loss.TiCoLoss.Args "Permalink to this definition")
    :   beta:
        :   Coefficient for the EMA update of the covariance
            Defaults to 0.9 [0].

        rho:
        :   Weight for the covariance term of the loss
            Defaults to 8.0 [0].

        gather\_distributed:
        :   If True, the cross-correlation matrices from all GPUs are
            gathered and summed before the loss calculation.

    Examples

    ```
    >>> # initialize loss function
    >>> loss_fn = TiCoLoss()
    >>>
    >>> # generate two random transforms of images
    >>> t0 = transforms(images)
    >>> t1 = transforms(images)
    >>>
    >>> # feed through model
    >>> out0, out1 = model(t0, t1)
    >>>
    >>> # calculate loss
    >>> loss = loss_fn(out0, out1)
    ```

    forward(*z\_a: Tensor*, *z\_b: Tensor*, *update\_covariance\_matrix: bool = True*) → Tensor[ï](#lightly.loss.tico_loss.TiCoLoss.forward "Permalink to this definition")
    :   Computes the TiCo loss.

        It maximizes the agreement among embeddings of different distorted versions of the same image
        while avoiding collapse using Covariance matrix.

        Parameters
        :   * **z\_a** â Tensor of shape [batch\_size, num\_features=256]. Output of the learned backbone.
            * **z\_b** â Tensor of shape [batch\_size, num\_features=256]. Output of the momentum updated backbone.
            * **update\_covariance\_matrix** â Parameter to update the covariance matrix at each iteration.

        Returns
        :   The computed loss.

        Raises
        :   * **AssertionError** â If z\_a or z\_b have a batch size <= 1.
            * **AssertionError** â If z\_a and z\_b do not have the same shape.

*class* lightly.loss.vicreg\_loss.VICRegLoss(*lambda\_param: float = 25.0*, *mu\_param: float = 25.0*, *nu\_param: float = 1.0*, *gather\_distributed: bool = False*, *eps: float = 0.0001*)[ï](#lightly.loss.vicreg_loss.VICRegLoss "Permalink to this definition")
:   Implementation of the VICReg loss [0].

    This implementation is based on the code published by the authors [1].

    * [0] VICReg, 2022, <https://arxiv.org/abs/2105.04906>
    * [1] <https://github.com/facebookresearch/vicreg/>

    lambda\_param[ï](#lightly.loss.vicreg_loss.VICRegLoss.lambda_param "Permalink to this definition")
    :   Scaling coefficient for the invariance term of the loss.

    mu\_param[ï](#lightly.loss.vicreg_loss.VICRegLoss.mu_param "Permalink to this definition")
    :   Scaling coefficient for the variance term of the loss.

    nu\_param[ï](#lightly.loss.vicreg_loss.VICRegLoss.nu_param "Permalink to this definition")
    :   Scaling coefficient for the covariance term of the loss.

    gather\_distributed[ï](#lightly.loss.vicreg_loss.VICRegLoss.gather_distributed "Permalink to this definition")
    :   If True, the cross-correlation matrices from all GPUs are gathered and
        summed before the loss calculation.

    eps[ï](#lightly.loss.vicreg_loss.VICRegLoss.eps "Permalink to this definition")
    :   Epsilon for numerical stability.

    Examples

    ```
    >>> # initialize loss function
    >>> loss_fn = VICRegLoss()
    >>>
    >>> # generate two random transforms of images
    >>> t0 = transforms(images)
    >>> t1 = transforms(images)
    >>>
    >>> # feed through model
    >>> out0, out1 = model(t0, t1)
    >>>
    >>> # calculate loss
    >>> loss = loss_fn(out0, out1)
    ```

    forward(*z\_a: Tensor*, *z\_b: Tensor*) → Tensor[ï](#lightly.loss.vicreg_loss.VICRegLoss.forward "Permalink to this definition")
    :   Returns VICReg loss.

        Parameters
        :   * **z\_a** â Tensor with shape (batch\_size, â¦, dim).
            * **z\_b** â Tensor with shape (batch\_size, â¦, dim).

        Returns
        :   The computed VICReg loss.

        Raises
        :   * **AssertionError** â If z\_a or z\_b have a batch size <= 1.
            * **AssertionError** â If z\_a and z\_b do not have the same shape.

*class* lightly.loss.vicregl\_loss.VICRegLLoss(*lambda\_param: float = 25.0*, *mu\_param: float = 25.0*, *nu\_param: float = 1.0*, *alpha: float = 0.75*, *gather\_distributed: bool = False*, *eps: float = 0.0001*, *num\_matches: Tuple[int, int] = (20, 4)*)[ï](#lightly.loss.vicregl_loss.VICRegLLoss "Permalink to this definition")
:   Implementation of the VICRegL loss from VICRegL paper [0].

    This implementation follows the code published by the authors [1].

    * [0]: VICRegL, 2022, <https://arxiv.org/abs/2210.01571>
    * [1]: <https://github.com/facebookresearch/VICRegL>

    lambda\_param[ï](#lightly.loss.vicregl_loss.VICRegLLoss.lambda_param "Permalink to this definition")
    :   Coefficient for the invariance term of the loss.

    mu\_param[ï](#lightly.loss.vicregl_loss.VICRegLLoss.mu_param "Permalink to this definition")
    :   Coefficient for the variance term of the loss.

    nu\_param[ï](#lightly.loss.vicregl_loss.VICRegLLoss.nu_param "Permalink to this definition")
    :   Coefficient for the covariance term of the loss.

    alpha[ï](#lightly.loss.vicregl_loss.VICRegLLoss.alpha "Permalink to this definition")
    :   Coefficient to weight global with local loss. The final loss is computed as
        (self.alpha \* global\_loss + (1-self.alpha) \* local\_loss).

    gather\_distributed[ï](#lightly.loss.vicregl_loss.VICRegLLoss.gather_distributed "Permalink to this definition")
    :   If True, the cross-correlation matrices from all gpus are gathered and
        summed before the loss calculation.

    eps[ï](#lightly.loss.vicregl_loss.VICRegLLoss.eps "Permalink to this definition")
    :   Epsilon for numerical stability.

    num\_matches[ï](#lightly.loss.vicregl_loss.VICRegLLoss.num_matches "Permalink to this definition")
    :   Number of local features to match using nearest neighbors.

    Examples

    ```
    >>> # initialize loss function
    >>> criterion = VICRegLLoss()
    >>> transform = VICRegLTransform(n_global_views=2, n_local_views=4)
    >>>
    >>> # generate two random transforms of images
    >>> views_and_grids = transform(images)
    >>> views = views_and_grids[:6]  # 2 global views + 4 local views
    >>> grids = views_and_grids[6:]
    >>>
    >>> # feed through model images
    >>> features = [model(view) for view in views]
    >>>
    >>> # calculate loss
    >>> loss = criterion(
    ...     global_view_features=features[:2],
    ...     global_view_grids=grids[:2],
    ...     local_view_features=features[2:],
    ...     local_view_grids=grids[2:],
    ... )
    ```

    forward(*global\_view\_features: Sequence[Tuple[Tensor, Tensor]]*, *global\_view\_grids: Sequence[Tensor]*, *local\_view\_features: Optional[Sequence[Tuple[Tensor, Tensor]]] = None*, *local\_view\_grids: Optional[Sequence[Tensor]] = None*) → Tensor[ï](#lightly.loss.vicregl_loss.VICRegLLoss.forward "Permalink to this definition")
    :   Computes the global and local VICRegL loss from the input features.

        Parameters
        :   * **global\_view\_features** â Sequence of (global\_features, local\_features) tuples from the global
              crop views. global\_features must have size
              (batch\_size, global\_feature\_dim) and local\_features must have size
              (batch\_size, grid\_height, grid\_width, local\_feature\_dim).
            * **global\_view\_grids** â Sequence of grid tensors from the global crop views. Every tensor must
              have shape (batch\_size, grid\_height, grid\_width, 2).
            * **local\_view\_features** â Sequence of (global\_features, local\_features) tuples from the local crop
              views. global\_features must have size
              (batch\_size, global\_feature\_dim) and local\_features must have size
              (batch\_size, grid\_height, grid\_width, local\_feature\_dim). Note that
              grid\_height and grid\_width can differ between global\_view\_features and
              local\_view\_features.
            * **local\_view\_grids** â Sequence of grid tensors from the local crop views. Every tensor must
              have shape (batch\_size, grid\_height, grid\_width, 2). Note that
              grid\_height and grid\_width can differ between global\_view\_features and
              local\_view\_features.

        Returns
        :   *Weighted sum of the global and local loss, calculated as* â self.alpha \* global\_loss + (1-self.alpha) \* local\_loss.

        Raises
        :   * **ValueError** â If the lengths of global\_view\_features and global\_view\_grids are not the same.
            * **ValueError** â If the lengths of local\_view\_features and local\_view\_grids are not the same.
            * **ValueError** â If only one of local\_view\_features or local\_view\_grids is set.

*class* lightly.loss.visreg\_loss.VISRegLoss(*lambda\_param: float = 0.9*, *num\_slices: int = 4096*, *lambda\_scale: float = 1.0*, *lambda\_shape: float = 1.0*, *lambda\_center: float = 1.0*, *gather\_distributed: bool = False*, *eps: float = 0.0001*)[ï](#lightly.loss.visreg_loss.VISRegLoss "Permalink to this definition")
:   Implementation of the VISReg loss [0].

    VISReg regularizes the projected embeddings with three decoupled terms:
    a center loss on the batch mean, a scale loss on the per-dimension
    standard deviation, and a sliced-Wasserstein shape loss that sketches
    the embedding distribution toward an isotropic Gaussian. The
    regularization is combined with the LeJEPA multi-view invariance loss:

    `total = (1 - lambda_param) * pred + lambda_param * reg` where
    `reg = lambda_scale * scale + lambda_shape * shape + lambda_center *
    center`.

    The implementation follows Algorithm 1 of the paper. The default
    `lambda_param=0.9` and equal component weights are the best settings
    reported for large datasets such as ImageNet-1K (Tables 3 and 12 in
    [0]); the paper recommends `lambda_param=0.6` for small datasets and
    increasing `lambda_shape` for long-tailed or low-rank data.

    In distributed training every device draws its own random slices and
    computes the loss on its local batch, so no communication is required
    and the effective number of slices grows with the world size (Section
    3.2 in [0]). This is the paperâs setting and the default. Note that
    this requires the random number generators of the devices to be seeded
    differently; identically seeded devices draw identical slices. Set
    `gather_distributed=True` to additionally gather the embeddings from
    all devices before computing the regularization statistics, which can
    help when the per-device batch is very small.

    * [0]: VISReg, Wu et al., 2026, <https://arxiv.org/abs/2606.02572>
    * [1]: <https://haiyuwu.github.io/visreg>

    lambda\_param[ï](#lightly.loss.visreg_loss.VISRegLoss.lambda_param "Permalink to this definition")
    :   Weight for the regularization term in [0, 1]. The
        invariance term is weighted by (1 - lambda\_param).

    num\_slices[ï](#lightly.loss.visreg_loss.VISRegLoss.num_slices "Permalink to this definition")
    :   Number of random 1D projection directions (slices) drawn
        per forward pass on each device.

    lambda\_scale[ï](#lightly.loss.visreg_loss.VISRegLoss.lambda_scale "Permalink to this definition")
    :   Weight for the scale loss inside the regularization term.

    lambda\_shape[ï](#lightly.loss.visreg_loss.VISRegLoss.lambda_shape "Permalink to this definition")
    :   Weight for the shape loss inside the regularization term.

    lambda\_center[ï](#lightly.loss.visreg_loss.VISRegLoss.lambda_center "Permalink to this definition")
    :   Weight for the center loss inside the regularization
        term.

    gather\_distributed[ï](#lightly.loss.visreg_loss.VISRegLoss.gather_distributed "Permalink to this definition")
    :   If True, the embeddings from all devices are
        gathered before computing the regularization statistics.

    eps[ï](#lightly.loss.visreg_loss.VISRegLoss.eps "Permalink to this definition")
    :   Numerical stability term for the shape loss normalization.

    Examples

    ```
    >>> # initialize loss function
    >>> loss_fn = VISRegLoss()
    >>>
    >>> # generate local and global views
    >>> local_views = [transform(images) for _ in range(n_local)]
    >>> global_views = [transform(images) for _ in range(n_global)]
    >>>
    >>> # project each view and stack to shape (V, N, D)
    >>> local_proj = torch.stack([model(v) for v in local_views])
    >>> global_proj = torch.stack([model(v) for v in global_views])
    >>>
    >>> # calculate loss
    >>> loss = loss_fn(local_proj=local_proj, global_proj=global_proj)
    ```

    \_\_init\_\_(*lambda\_param: float = 0.9*, *num\_slices: int = 4096*, *lambda\_scale: float = 1.0*, *lambda\_shape: float = 1.0*, *lambda\_center: float = 1.0*, *gather\_distributed: bool = False*, *eps: float = 0.0001*)[ï](#lightly.loss.visreg_loss.VISRegLoss.__init__ "Permalink to this definition")
    :   Initializes the VISRegLoss module with the specified parameters.

        Parameters
        :   * **lambda\_param** â Weight for the regularization term in `[0, 1]`.
              The invariance term is weighted by `1 - lambda_param`.
            * **num\_slices** â Number of random 1D projection directions (slices)
              drawn per forward pass on each device.
            * **lambda\_scale** â Weight for the scale loss inside the regularization
              term.
            * **lambda\_shape** â Weight for the shape loss inside the regularization
              term.
            * **lambda\_center** â Weight for the center loss inside the
              regularization term.
            * **gather\_distributed** â If True, the embeddings from all devices are
              gathered before computing the regularization statistics.
            * **eps** â Numerical stability term for the shape loss normalization.

        Raises
        :   **ValueError** â If any parameter is outside its valid range or if
            gather\_distributed is True but torch.distributed is not
            available.

    forward(*\**, *local\_proj: Tensor*, *global\_proj: Tensor*) → Tensor[ï](#lightly.loss.visreg_loss.VISRegLoss.forward "Permalink to this definition")
    :   Computes the VISReg loss for a batch of multi-view projections.

        Parameters
        :   * **local\_proj** â Local-view projected embeddings of shape
              `(Vl, N, D)` where `Vl` is the number of local views,
              `N` is the batch size, and `D` is the projection
              dimensionality.
            * **global\_proj** â Global-view projected embeddings of shape
              `(Vg, N, D)` where `Vg` is the number of global views.

        Returns
        :   The combined VISReg loss.

    forward\_components(*\**, *local\_proj: Tensor*, *global\_proj: Tensor*) → VISRegLossComponents[ï](#lightly.loss.visreg_loss.VISRegLoss.forward_components "Permalink to this definition")
    :   Computes the VISReg loss and returns all components separately.

        The prediction term pulls every view, global and local, toward the
        centroid of the global views (Eq. 8 in the paper). The
        regularization terms are computed over all views with each viewâs
        batch treated as an independent sample set.

        Parameters
        :   * **local\_proj** â Local-view projected embeddings of shape
              `(Vl, N, D)` where `Vl` is the number of local views,
              `N` is the batch size, and `D` is the projection
              dimensionality.
            * **global\_proj** â Global-view projected embeddings of shape
              `(Vg, N, D)` where `Vg` is the number of global views.

        Returns
        :   A VISRegLossComponents tuple with the total loss and the
            individual pred, scale, shape, and center losses.

        Raises
        :   **ValueError** â If the projections have invalid shapes or a batch
            size smaller than two.

<a id="docs-lightly-ai-self-supervised-learning-lightly-models-html"></a>

## Source: https://docs.lightly.ai/self-supervised-learning/lightly.models.html

# lightly.models[ï](#module-lightly.models "Permalink to this heading")

The lightly.models package provides model implementations.

Example implementations for all models can be found here:
[Model Examples](https://docs.lightly.ai/self-supervised-learning/examples/models.html)

The package contains an implementation of the commonly used ResNet and
adaptations of the architecture which make self-supervised learning simpler.

The package also hosts the Lightly model zoo - a list of downloadable ResNet
checkpoints.

## .resnet[ï](#module-lightly.models.resnet "Permalink to this heading")

Custom ResNet Implementation

Note that the architecture we present here differs from the one used in
torchvision. We replace the first 7x7 convolution by a 3x3 convolution to make
the model faster and run better on smaller input image resolutions.

Furthermore, we introduce a resnet-9 variant for extra small models. These can
run for example on a microcontroller with 100kBytes of storage.

*class* lightly.models.resnet.BasicBlock(*in\_planes: int*, *planes: int*, *stride: int = 1*, *num\_splits: int = 0*)[ï](#lightly.models.resnet.BasicBlock "Permalink to this definition")
:   Implementation of the ResNet Basic Block.

    in\_planes[ï](#lightly.models.resnet.BasicBlock.in_planes "Permalink to this definition")
    :   Number of input channels.

    planes[ï](#lightly.models.resnet.BasicBlock.planes "Permalink to this definition")
    :   Number of channels.

    stride[ï](#lightly.models.resnet.BasicBlock.stride "Permalink to this definition")
    :   Stride of the first convolutional.

    forward(*x: Tensor*) → Tensor[ï](#lightly.models.resnet.BasicBlock.forward "Permalink to this definition")
    :   Forward pass through basic ResNet block.

        Parameters
        :   **x** â Tensor of shape bsz x channels x W x H

        Returns
        :   Tensor of shape bsz x channels x W x H

*class* lightly.models.resnet.Bottleneck(*in\_planes: int*, *planes: int*, *stride: int = 1*, *num\_splits: int = 0*)[ï](#lightly.models.resnet.Bottleneck "Permalink to this definition")
:   Implementation of the ResNet Bottleneck Block.

    in\_planes[ï](#lightly.models.resnet.Bottleneck.in_planes "Permalink to this definition")
    :   Number of input channels.

    planes[ï](#lightly.models.resnet.Bottleneck.planes "Permalink to this definition")
    :   Number of channels.

    stride[ï](#lightly.models.resnet.Bottleneck.stride "Permalink to this definition")
    :   Stride of the first convolutional.

    forward(*x: Tensor*) → Tensor[ï](#lightly.models.resnet.Bottleneck.forward "Permalink to this definition")
    :   Forward pass through bottleneck ResNet block.

        Parameters
        :   **x** â Tensor of shape bsz x channels x W x H

        Returns
        :   Tensor of shape bsz x channels x W x H

*class* lightly.models.resnet.ResNet(*block: type[lightly.models.resnet.BasicBlock] = <class 'lightly.models.resnet.BasicBlock'>, layers: ~typing.List[int] = [2, 2, 2, 2], num\_classes: int = 10, width: float = 1.0, num\_splits: int = 0*)[ï](#lightly.models.resnet.ResNet "Permalink to this definition")
:   ResNet implementation.

    [1] Kaiming He, Xiangyu Zhang, Shaoqing Ren, Jian Sun
    Deep Residual Learning for Image Recognition. arXiv:1512.03385

    block[ï](#lightly.models.resnet.ResNet.block "Permalink to this definition")
    :   ResNet building block type.

    layers[ï](#lightly.models.resnet.ResNet.layers "Permalink to this definition")
    :   List of blocks per layer.

    num\_classes[ï](#lightly.models.resnet.ResNet.num_classes "Permalink to this definition")
    :   Number of classes in final softmax layer.

    width[ï](#lightly.models.resnet.ResNet.width "Permalink to this definition")
    :   Multiplier for ResNet width.

    forward(*x: Tensor*) → Tensor[ï](#lightly.models.resnet.ResNet.forward "Permalink to this definition")
    :   Forward pass through ResNet.

        Parameters
        :   **x** â Tensor of shape bsz x channels x W x H

        Returns
        :   Output tensor of shape bsz x num\_classes

lightly.models.resnet.ResNetGenerator(*name: str = 'resnet-18'*, *width: float = 1*, *num\_classes: int = 10*, *num\_splits: int = 0*) → [ResNet](#lightly.models.resnet.ResNet "lightly.models.resnet.ResNet")[ï](#lightly.models.resnet.ResNetGenerator "Permalink to this definition")
:   Builds and returns the specified ResNet.

    Parameters
    :   * **name** â ResNet version from resnet-{9, 18, 34, 50, 101, 152}.
        * **width** â ResNet width.
        * **num\_classes** â Output dim of the last layer.
        * **num\_splits** â Number of splits to use for SplitBatchNorm (for MoCo model).
          Increase this number to simulate multi-gpu behavior.
          E.g. num\_splits=8 simulates a 8-GPU cluster.
          num\_splits=0 uses normal PyTorch BatchNorm.

    Returns
    :   ResNet as nn.Module.

    Examples

    ```
    >>> # binary classifier with ResNet-34
    >>> from lightly.models import ResNetGenerator
    >>> resnet = ResNetGenerator("resnet-34", num_classes=2)
    ```

## .zoo[ï](#module-lightly.models.zoo "Permalink to this heading")

Lightly Model Zoo

lightly.models.zoo.checkpoints() → List[str][ï](#lightly.models.zoo.checkpoints "Permalink to this definition")
:   Returns the Lightly model zoo as a list of checkpoints.

    Checkpoints:
    :   ResNet-9:
        :   SimCLR with width = 0.0625 and num\_ftrs = 16

        ResNet-9:
        :   SimCLR with width = 0.125 and num\_ftrs = 16

        ResNet-18:
        :   SimCLR with width = 1.0 and num\_ftrs = 16

        ResNet-18:
        :   SimCLR with width = 1.0 and num\_ftrs = 32

        ResNet-34:
        :   SimCLR with width = 1.0 and num\_ftrs = 16

        ResNet-34:
        :   SimCLR with width = 1.0 and num\_ftrs = 32

    Returns
    :   A list of available checkpoints as URLs.

The lightly.models.modules package provides reusable modules.

This package contains reusable modules such as the NNmemoryBankModule which
can be combined with any lightly model.

## .nn\_memory\_bank[ï](#module-lightly.models.modules.nn_memory_bank "Permalink to this heading")

Nearest Neighbour Memory Bank Module

*class* lightly.models.modules.nn\_memory\_bank.NNMemoryBankModule(*size: Union[int, Sequence[int]]*)[ï](#lightly.models.modules.nn_memory_bank.NNMemoryBankModule "Permalink to this definition")
:   Nearest Neighbour Memory Bank implementation

    This class implements a nearest neighbour memory bank as described in the
    NNCLR paper[0]. During the forward pass we return the nearest neighbour
    from the memory bank.

    [0] NNCLR, 2021, <https://arxiv.org/abs/2104.14548>

    size[ï](#lightly.models.modules.nn_memory_bank.NNMemoryBankModule.size "Permalink to this definition")
    :   Size of the memory bank as (num\_features, dim) tuple. If num\_features is 0
        then the memory bank is disabled.

    Examples

    ```
    >>> criterion = NTXentLoss(temperature=0.1)
    >>>
    >>> nn_replacer = NNMemoryBankModule(size=(2**16, 128))
    >>>
    >>> # forward pass
    >>> (z0, p0), (z1, p1) = model(x0), model(x1)
    >>> z0 = nn_replacer(z0.detach(), update=False)
    >>> z1 = nn_replacer(z1.detach(), update=True)
    >>>
    >>> loss = 0.5 * (criterion(z0, p1) + criterion(z1, p0))
    ```

    forward(*output: Tensor*, *update: bool = False*) → Tensor[ï](#lightly.models.modules.nn_memory_bank.NNMemoryBankModule.forward "Permalink to this definition")
    :   Returns nearest neighbour of output tensor from memory bank

        Parameters
        :   * **output** â The torch tensor for which you want the nearest neighbour
            * **update** â If True updated the memory bank by adding output to it

## .heads[ï](#module-lightly.models.modules.heads "Permalink to this heading")

Projection and Prediction Heads for Self-supervised Learning

*class* lightly.models.modules.heads.BYOLPredictionHead(*input\_dim: int = 256*, *hidden\_dim: int = 4096*, *output\_dim: int = 256*)[ï](#lightly.models.modules.heads.BYOLPredictionHead "Permalink to this definition")
:   Prediction head used for BYOL.

    âThis MLP consists in a linear layer with output size 4096 followed by
    batch normalization, rectified linear units (ReLU), and a final
    linear layer with output dimension 256.â [0]

    * [0]: BYOL, 2020, <https://arxiv.org/abs/2006.07733>

*class* lightly.models.modules.heads.BYOLProjectionHead(*input\_dim: int = 2048*, *hidden\_dim: int = 4096*, *output\_dim: int = 256*)[ï](#lightly.models.modules.heads.BYOLProjectionHead "Permalink to this definition")
:   Projection head used for BYOL.

    âThis MLP consists in a linear layer with output size 4096 followed by
    batch normalization, rectified linear units (ReLU), and a final
    linear layer with output dimension 256.â [0]

    * [0]: BYOL, 2020, <https://arxiv.org/abs/2006.07733>

*class* lightly.models.modules.heads.BarlowTwinsProjectionHead(*input\_dim: int = 2048*, *hidden\_dim: int = 8192*, *output\_dim: int = 8192*)[ï](#lightly.models.modules.heads.BarlowTwinsProjectionHead "Permalink to this definition")
:   Projection head used for Barlow Twins.

    âThe projector network has three linear layers, each with 8192 output
    units. The first two layers of the projector are followed by a batch
    normalization layer and rectified linear units.â [0]

    * [0]: 2021, Barlow Twins, <https://arxiv.org/abs/2103.03230>

*class* lightly.models.modules.heads.CAPIProjectionHead(*input\_dim: int = 384*, *num\_clusters: int = 16384*, *bias: bool = False*, *weight\_norm: bool = False*)[ï](#lightly.models.modules.heads.CAPIProjectionHead "Permalink to this definition")
:   Projection head for CAPI [0].

    L2-normalizes the input features and projects them with a single linear layer
    to cluster logits. The linear layer weights are the cluster prototypes. The
    same head is used for the student and, with its own weights, for the teacherâs
    online clustering.

    * [0]: CAPI: Cluster and Predict Latent Patches for Improved Masked Image Modeling, 2025, <https://arxiv.org/abs/2502.08769>

    input\_dim[ï](#lightly.models.modules.heads.CAPIProjectionHead.input_dim "Permalink to this definition")
    :   The input dimension of the head.

    num\_clusters[ï](#lightly.models.modules.heads.CAPIProjectionHead.num_clusters "Permalink to this definition")
    :   Number of clusters, i.e. the number of output prototypes.

    bias[ï](#lightly.models.modules.heads.CAPIProjectionHead.bias "Permalink to this definition")
    :   If True, the linear layer uses a bias term.

    weight\_norm[ï](#lightly.models.modules.heads.CAPIProjectionHead.weight_norm "Permalink to this definition")
    :   If True, the prototypes are weight-normalized to unit norm with a
        fixed scale, as used for the student head in the reference. The
        teacherâs clustering head leaves this disabled.

    Examples

    ```
    >>> # project 384-dimensional features to 16384 cluster logits
    >>> head = CAPIProjectionHead(input_dim=384, num_clusters=16384)
    >>>
    >>> # features has shape (batch_size, sequence_length, 384)
    >>> logits = head(features)  # (batch_size, sequence_length, 16384)
    ```

    forward(*x: Tensor*) → Tensor[ï](#lightly.models.modules.heads.CAPIProjectionHead.forward "Permalink to this definition")
    :   Projects L2-normalized features to cluster logits.

        Parameters
        :   **x** â Input features of shape (â¦, input\_dim).

        Returns
        :   Cluster logits of shape (â¦, num\_clusters).

*class* lightly.models.modules.heads.DINOProjectionHead(*input\_dim: int = 2048*, *hidden\_dim: int = 2048*, *bottleneck\_dim: int = 256*, *output\_dim: int = 65536*, *batch\_norm: bool = False*, *freeze\_last\_layer: int = -1*, *norm\_last\_layer: bool = True*)[ï](#lightly.models.modules.heads.DINOProjectionHead "Permalink to this definition")
:   Projection head used in DINO.

    âThe projection head consists of a 3-layer multi-layer perceptron (MLP)
    with hidden dimension 2048 followed by l2 normalization and a weight
    normalized fully connected layer with K dimensions, which is similar to the
    design from SwAV [1].â [0]

    * [0]: DINO, 2021, <https://arxiv.org/abs/2104.14294>
    * [1]: SwAV, 2020, <https://arxiv.org/abs/2006.09882>

    input\_dim[ï](#lightly.models.modules.heads.DINOProjectionHead.input_dim "Permalink to this definition")
    :   The input dimension of the head.

    hidden\_dim[ï](#lightly.models.modules.heads.DINOProjectionHead.hidden_dim "Permalink to this definition")
    :   The hidden dimension.

    bottleneck\_dim[ï](#lightly.models.modules.heads.DINOProjectionHead.bottleneck_dim "Permalink to this definition")
    :   Dimension of the bottleneck in the last layer of the head.

    output\_dim[ï](#lightly.models.modules.heads.DINOProjectionHead.output_dim "Permalink to this definition")
    :   The output dimension of the head.

    batch\_norm[ï](#lightly.models.modules.heads.DINOProjectionHead.batch_norm "Permalink to this definition")
    :   Whether to use batch norm or not. Should be set to False when using
        a vision transformer backbone.

    freeze\_last\_layer[ï](#lightly.models.modules.heads.DINOProjectionHead.freeze_last_layer "Permalink to this definition")
    :   Number of epochs during which we keep the output layer fixed.
        Typically doing so during the first epoch helps training. Try
        increasing this value if the loss does not decrease.

    norm\_last\_layer[ï](#lightly.models.modules.heads.DINOProjectionHead.norm_last_layer "Permalink to this definition")
    :   Whether or not to weight normalize the last layer of the DINO head.
        Not normalizing leads to better performance but can make the
        training unstable.

    cancel\_last\_layer\_gradients(*current\_epoch: int*) → None[ï](#lightly.models.modules.heads.DINOProjectionHead.cancel_last_layer_gradients "Permalink to this definition")
    :   Cancel last layer gradients to stabilize the training.

    forward(*x: Tensor*) → Tensor[ï](#lightly.models.modules.heads.DINOProjectionHead.forward "Permalink to this definition")
    :   Computes one forward pass through the head.

*class* lightly.models.modules.heads.DINOv2ProjectionHead(*input\_dim: int = 2048*, *hidden\_dim: int = 2048*, *bottleneck\_dim: int = 256*, *output\_dim: int = 65536*, *batch\_norm: bool = False*)[ï](#lightly.models.modules.heads.DINOv2ProjectionHead "Permalink to this definition")
:   forward(*x: Tensor*) → Tensor[ï](#lightly.models.modules.heads.DINOv2ProjectionHead.forward "Permalink to this definition")
    :   Computes one forward pass through the projection head.

        Parameters
        :   **x** â Input of shape bsz x num\_ftrs.

*class* lightly.models.modules.heads.DenseCLProjectionHead(*input\_dim: int = 2048*, *hidden\_dim: int = 2048*, *output\_dim: int = 128*)[ï](#lightly.models.modules.heads.DenseCLProjectionHead "Permalink to this definition")
:   Projection head for DenseCL [0].

    The projection head consists of a 2-layer MLP. It can be used for global and local
    features.

    * [0]: 2021, DenseCL: <https://arxiv.org/abs/2011.09157>

*class* lightly.models.modules.heads.LeJEPAProjectionHead(*input\_dim: int*, *hidden\_dim: int = 2048*, *output\_dim: int = 64*, *num\_layers: int = 3*)[ï](#lightly.models.modules.heads.LeJEPAProjectionHead "Permalink to this definition")
:   Projection head used for LeJEPA.

    LeJEPA applies a projector (a multi-layer perceptron) on top of the
    backbone and computes the SIGReg and invariance losses on the
    projected embeddings. [0] The default is a 3-layer MLP with
    BatchNorm and ReLU, matching the reference implementation. [1]

    * [0]: LeJEPA, 2025, <https://arxiv.org/abs/2511.08544>
    * [1]: <https://github.com/galilai-group/lejepa>

*class* lightly.models.modules.heads.LeWMProjectionHead(*input\_dim: int*, *hidden\_dim: int = 2048*, *output\_dim: int = 192*, *batch\_norm: bool = True*)[ï](#lightly.models.modules.heads.LeWMProjectionHead "Permalink to this definition")
:   Projection head used for LeWM.

    Warning

    Experimental. This head may change in a minor release.

    LeWM projects the backbone features to the width of the predictor and
    computes the prediction and SIGReg losses on the projected embeddings. The
    head is an MLP with one hidden layer: a linear layer, batch normalization, a
    GELU and a second linear layer, as in the official implementation [1].

    * [0]: LeWorldModel, 2026, <https://arxiv.org/abs/2603.19312>
    * [1]: <https://github.com/lucas-maes/le-wm>

*class* lightly.models.modules.heads.MMCRProjectionHead(*input\_dim: int = 2048*, *hidden\_dim: int = 8192*, *output\_dim: int = 512*, *num\_layers: int = 2*, *batch\_norm: bool = True*, *use\_bias: bool = False*)[ï](#lightly.models.modules.heads.MMCRProjectionHead "Permalink to this definition")
:   Projection head used for MMCR.

    âFollowing Chen et al. (14), we append a small perceptron to the output
    of the average pooling layer of the ResNet so that zi = g(h(xi)), where
    h is the ResNet and g is the MLP.â [0]

    * [0]: MMCR, 2023, <https://arxiv.org/abs/2303.03307>

*class* lightly.models.modules.heads.MSNProjectionHead(*input\_dim: int = 768*, *hidden\_dim: int = 2048*, *output\_dim: int = 256*)[ï](#lightly.models.modules.heads.MSNProjectionHead "Permalink to this definition")
:   Projection head for MSN [0].

    âWe train with a 3-layer projection head with output dimension 256 and
    batch-normalization at the input and hidden layers..â [0]

    Code inspired by [1].

    * [0]: Masked Siamese Networks, 2022, <https://arxiv.org/abs/2204.07141>
    * [1]: <https://github.com/facebookresearch/msn>

    input\_dim[ï](#lightly.models.modules.heads.MSNProjectionHead.input_dim "Permalink to this definition")
    :   Input dimension, default value 768 is for a ViT base model.

    hidden\_dim[ï](#lightly.models.modules.heads.MSNProjectionHead.hidden_dim "Permalink to this definition")
    :   Hidden dimension.

    output\_dim[ï](#lightly.models.modules.heads.MSNProjectionHead.output_dim "Permalink to this definition")
    :   Output dimension.

*class* lightly.models.modules.heads.MoCoProjectionHead(*input\_dim: int = 2048*, *hidden\_dim: int = 2048*, *output\_dim: int = 128*, *num\_layers: int = 2*, *batch\_norm: bool = False*)[ï](#lightly.models.modules.heads.MoCoProjectionHead "Permalink to this definition")
:   Projection head used for MoCo.

    â(â¦) we replace the fc head in MoCo with a 2-layer MLP head (hidden layer
    2048-d, with ReLU)â [1]

    âThe projection head is a 3-layer MLP. The prediction head is a 2-layer MLP. The
    hidden layers of both MLPs are 4096-d and are with ReLU; the output layers of both
    MLPs are 256-d, without ReLU. In MoCo v3, all layers in both MLPs have BNâ [2]

    * [0]: MoCo v1, 2020, <https://arxiv.org/abs/1911.05722>
    * [1]: MoCo v2, 2020, <https://arxiv.org/abs/2003.04297>
    * [2]: MoCo v3, 2021, <https://arxiv.org/abs/2104.02057>

*class* lightly.models.modules.heads.NNCLRPredictionHead(*input\_dim: int = 256*, *hidden\_dim: int = 4096*, *output\_dim: int = 256*)[ï](#lightly.models.modules.heads.NNCLRPredictionHead "Permalink to this definition")
:   Prediction head used for NNCLR.

    âThe architecture of the prediction MLP g is 2 fully-connected layers
    of size [4096,d]. The hidden layer of the prediction MLP is followed by
    batch-norm and ReLU. The last layer has no batch-norm or activation.â [0]

    * [0]: NNCLR, 2021, <https://arxiv.org/abs/2104.14548>

*class* lightly.models.modules.heads.NNCLRProjectionHead(*input\_dim: int = 2048*, *hidden\_dim: int = 2048*, *output\_dim: int = 256*)[ï](#lightly.models.modules.heads.NNCLRProjectionHead "Permalink to this definition")
:   Projection head used for NNCLR.

    âThe architectureof the projection MLP is 3 fully connected layers of sizes
    [2048,2048,d] where d is the embedding size used to apply the loss. We use
    d = 256 in the experiments unless otherwise stated. All fully-connected
    layers are followed by batch-normalization [36]. All the batch-norm layers
    except the last layer are followed by ReLU activation.â [0]

    * [0]: NNCLR, 2021, <https://arxiv.org/abs/2104.14548>

*class* lightly.models.modules.heads.ProjectionHead(*blocks: Sequence[Union[Tuple[int, int, Optional[Module], Optional[Module]], Tuple[int, int, Optional[Module], Optional[Module], bool]]]*)[ï](#lightly.models.modules.heads.ProjectionHead "Permalink to this definition")
:   Base class for all projection and prediction heads.

    Parameters
    :   **blocks** â List of tuples, each denoting one block of the projection head MLP.
        Each tuple reads (in\_features, out\_features, batch\_norm\_layer,
        non\_linearity\_layer, use\_bias (optional)).

    Examples

    ```
    >>> # the following projection head has two blocks
    >>> # the first block uses batch norm an a ReLU non-linearity
    >>> # the second block is a simple linear layer
    >>> projection_head = ProjectionHead([
    >>>     (256, 256, nn.BatchNorm1d(256), nn.ReLU()),
    >>>     (256, 128, None, None)
    >>> ])
    ```

    forward(*x: Tensor*) → Tensor[ï](#lightly.models.modules.heads.ProjectionHead.forward "Permalink to this definition")
    :   Computes one forward pass through the projection head.

        Parameters
        :   **x** â Input of shape bsz x num\_ftrs.

*class* lightly.models.modules.heads.SMoGPredictionHead(*input\_dim: int = 128*, *hidden\_dim: int = 2048*, *output\_dim: int = 128*)[ï](#lightly.models.modules.heads.SMoGPredictionHead "Permalink to this definition")
:   Prediction head used for SMoG.

    âThe two kinds of head are both a two-layer MLP and their hidden layer is
    followed by a BatchNorm [28] and an activation function. (â¦) The output
    layer of projection head also has BNâ [0]

    * [0]: SMoG, 2022, <https://arxiv.org/pdf/2207.06167.pdf>

*class* lightly.models.modules.heads.SMoGProjectionHead(*input\_dim: int = 2048*, *hidden\_dim: int = 2048*, *output\_dim: int = 128*)[ï](#lightly.models.modules.heads.SMoGProjectionHead "Permalink to this definition")
:   Projection head used for SMoG.

    âThe two kinds of head are both a two-layer MLP and their hidden layer is
    followed by a BatchNorm [28] and an activation function. (â¦) The output
    layer of projection head also has BNâ [0]

    * [0]: SMoG, 2022, <https://arxiv.org/pdf/2207.06167.pdf>

*class* lightly.models.modules.heads.SMoGPrototypes(*group\_features: Tensor*, *beta: float*)[ï](#lightly.models.modules.heads.SMoGPrototypes "Permalink to this definition")
:   SMoG prototypes module for synchronous momentum grouping.

    Parameters
    :   * **group\_features** â Tensor containing the group features.
        * **beta** â Beta parameter for momentum updating.

    assign\_groups(*x: Tensor*) → Tensor[ï](#lightly.models.modules.heads.SMoGPrototypes.assign_groups "Permalink to this definition")
    :   Assigns each representation in x to a group based on cosine similarity.

        Parameters
        :   **x** â Tensor of shape (bsz, dim).

        Returns
        :   Tensor of shape (bsz,) indicating group assignments.

    forward(*x: Tensor*, *group\_features: Tensor*, *temperature: float = 0.1*) → Tensor[ï](#lightly.models.modules.heads.SMoGPrototypes.forward "Permalink to this definition")
    :   Computes the logits for given model outputs and group features.

        Parameters
        :   * **x** â Tensor of shape bsz x dim.
            * **group\_features** â Momentum updated group features of shape n\_groups x dim.
            * **temperature** â Temperature parameter for calculating the logits.

        Returns
        :   The computed logits.

    get\_updated\_group\_features(*x: Tensor*) → Tensor[ï](#lightly.models.modules.heads.SMoGPrototypes.get_updated_group_features "Permalink to this definition")
    :   Performs the synchronous momentum update of the group vectors.

        Parameters
        :   **x** â Tensor of shape bsz x dim.

        Returns
        :   The updated group features.

    set\_group\_features(*x: Tensor*) → None[ï](#lightly.models.modules.heads.SMoGPrototypes.set_group_features "Permalink to this definition")
    :   Sets the group features and asserts they donât require gradient.

*class* lightly.models.modules.heads.SimCLRProjectionHead(*input\_dim: int = 2048*, *hidden\_dim: int = 2048*, *output\_dim: int = 128*, *num\_layers: int = 2*, *batch\_norm: bool = True*)[ï](#lightly.models.modules.heads.SimCLRProjectionHead "Permalink to this definition")
:   Projection head used for SimCLR.

    âWe use a MLP with one hidden layer to obtain zi = g(h) = W\_2 \* Ï(W\_1 \* h)
    where Ï is a ReLU non-linearity.â [0]

    âWe use a 3-layer MLP projection head on top of a ResNet encoder.â [1]

    * [0] SimCLR v1, 2020, <https://arxiv.org/abs/2002.05709>
    * [1] SimCLR v2, 2020, <https://arxiv.org/abs/2006.10029>

*class* lightly.models.modules.heads.SimSiamPredictionHead(*input\_dim: int = 2048*, *hidden\_dim: int = 512*, *output\_dim: int = 2048*)[ï](#lightly.models.modules.heads.SimSiamPredictionHead "Permalink to this definition")
:   Prediction head used for SimSiam.

    âThe prediction MLP (h) has BN applied to its hidden fc layers. Its output
    fc does not have BN (â¦) or ReLU. This MLP has 2 layers.â [0]

    * [0]: SimSiam, 2020, <https://arxiv.org/abs/2011.10566>

*class* lightly.models.modules.heads.SimSiamProjectionHead(*input\_dim: int = 2048*, *hidden\_dim: int = 2048*, *output\_dim: int = 2048*)[ï](#lightly.models.modules.heads.SimSiamProjectionHead "Permalink to this definition")
:   Projection head used for SimSiam.

    âThe projection MLP (in f) has BN applied to each fully-connected (fc)
    layer, including its output fc. Its output fc has no ReLU. The hidden fc is
    2048-d. This MLP has 3 layers.â [0]

    * [0]: SimSiam, 2020, <https://arxiv.org/abs/2011.10566>

*class* lightly.models.modules.heads.SwaVProjectionHead(*input\_dim: int = 2048*, *hidden\_dim: int = 2048*, *output\_dim: int = 128*)[ï](#lightly.models.modules.heads.SwaVProjectionHead "Permalink to this definition")
:   Projection head used for SwaV.

    * [0]: SwAV, 2020, <https://arxiv.org/abs/2006.09882>

*class* lightly.models.modules.heads.SwaVPrototypes(*input\_dim: int = 128*, *n\_prototypes: Union[List[int], int] = 3000*, *n\_steps\_frozen\_prototypes: int = 0*)[ï](#lightly.models.modules.heads.SwaVPrototypes "Permalink to this definition")
:   Multihead Prototypes used for SwaV.

    Each output feature is assigned to a prototype, SwaV solves the swapped
    prediction problem where the features of one augmentation are used to
    predict the assigned prototypes of the other augmentation.

    input\_dim[ï](#lightly.models.modules.heads.SwaVPrototypes.input_dim "Permalink to this definition")
    :   The input dimension of the head.

    n\_prototypes[ï](#lightly.models.modules.heads.SwaVPrototypes.n_prototypes "Permalink to this definition")
    :   Number of prototypes.

    n\_steps\_frozen\_prototypes[ï](#lightly.models.modules.heads.SwaVPrototypes.n_steps_frozen_prototypes "Permalink to this definition")
    :   Number of steps during which we keep the prototypes fixed.

    Examples

    ```
    >>> # use features with 128 dimensions and 512 prototypes
    >>> prototypes = SwaVPrototypes(128, 512)
    >>>
    >>> # pass batch through backbone and projection head.
    >>> features = model(x)
    >>> features = nn.functional.normalize(features, dim=1, p=2)
    >>>
    >>> # logits has shape bsz x 512
    >>> logits = prototypes(features)
    ```

    forward(*x: Tensor*, *step: Optional[int] = None*) → Union[Tensor, List[Tensor]][ï](#lightly.models.modules.heads.SwaVPrototypes.forward "Permalink to this definition")
    :   Forward pass of the SwaVPrototypes module.

        Parameters
        :   * **x** â Input tensor.
            * **step** â Current training step.

        Returns
        :   The logits after passing through the prototype heads. Returns a single tensor
            if thereâs one prototype head, otherwise returns a list of tensors.

    normalize() → None[ï](#lightly.models.modules.heads.SwaVPrototypes.normalize "Permalink to this definition")
    :   Normalizes the prototypes so that they are on the unit sphere.

*class* lightly.models.modules.heads.TiCoProjectionHead(*input\_dim: int = 2048*, *hidden\_dim: int = 4096*, *output\_dim: int = 256*)[ï](#lightly.models.modules.heads.TiCoProjectionHead "Permalink to this definition")
:   Projection head used for TiCo.

    âThis MLP consists in a linear layer with output size 4096 followed by
    batch normalization, rectified linear units (ReLU), and a final
    linear layer with output dimension 256.â [0]

    * [0]: TiCo, 2022, <https://arxiv.org/pdf/2206.10698.pdf>

*class* lightly.models.modules.heads.VICRegProjectionHead(*input\_dim: int = 2048*, *hidden\_dim: int = 8192*, *output\_dim: int = 8192*, *num\_layers: int = 3*)[ï](#lightly.models.modules.heads.VICRegProjectionHead "Permalink to this definition")
:   Projection head used for VICReg.

    âThe projector network has three linear layers, each with 8192 output
    units. The first two layers of the projector are followed by a batch
    normalization layer and rectified linear units.â [0]

    * [0]: 2022, VICReg, <https://arxiv.org/pdf/2105.04906.pdf>

*class* lightly.models.modules.heads.VicRegLLocalProjectionHead(*input\_dim: int = 2048*, *hidden\_dim: int = 8192*, *output\_dim: int = 8192*)[ï](#lightly.models.modules.heads.VicRegLLocalProjectionHead "Permalink to this definition")
:   Projection head used for the local head of VICRegL.

    âThe projector network has three linear layers. The first two layers of the projector
    are followed by a batch normalization layer and rectified linear units.â [0]

    * [0]: 2022, VICRegL, <https://arxiv.org/abs/2210.01571>

## .world\_model[ï](#module-lightly.models.modules.world_model "Permalink to this heading")

Building blocks for world models.

A world model predicts how an environment evolves. A latent world model does it
in embedding space: it predicts the embedding of the next frame from the
embeddings of the past frames, optionally conditioned on the action that was
taken.

The modules here are parts that latent world models share.
`ActionEncoder` turns what the agent did into an embedding,
`LatentDynamicsPredictor` maps embeddings and optional actions to future
embeddings, `PredictorBlock` is its conditioned transformer block, and
`AdaLNZero` is the AdaLN-Zero conditioning projection â both reusable on
their own.

The image encoder is deliberately absent. A predictor reads embeddings, not
pixels, so any backbone in [`lightly.models`](#module-lightly.models "lightly.models") works as an encoder, trained
from scratch or frozen and pretrained. Reconstruction decoders and reward, value
or continue heads belong here too when a method trains them jointly with the
dynamics.

Out of scope: environments, trajectory collection and planning solvers. They
need an environment, an episode or a discount factor to be meaningful, which
makes them the job of a control library.

Warning

This subpackage is new. The shapes and signatures here â including the
`conditional` and `causal` options, `PredictorBlock` and
`AdaLNZero` â may change in a minor release while the remaining
world model methods are added.

*class* lightly.models.modules.world\_model.conditioning.ActionEncoder(*\**, *action\_dim: int*, *output\_dim: int*, *hidden\_dim: int | None = None*)[ï](#lightly.models.modules.world_model.conditioning.ActionEncoder "Permalink to this definition")
:   Maps continuous action vectors to conditioning embeddings.

    The module applies the same MLP to every timestep of a batch of action
    sequences. Concatenate the action with the proprioceptive state before
    calling it to condition on both.

    action\_dim[ï](#lightly.models.modules.world_model.conditioning.ActionEncoder.action_dim "Permalink to this definition")
    :   Dimension of a single action vector.

    output\_dim[ï](#lightly.models.modules.world_model.conditioning.ActionEncoder.output_dim "Permalink to this definition")
    :   Dimension of the conditioning embedding.

    mlp[ï](#lightly.models.modules.world_model.conditioning.ActionEncoder.mlp "Permalink to this definition")
    :   The multi-layer perceptron applied to each action vector.

    Examples

    ```
    >>> action_encoder = ActionEncoder(action_dim=2, output_dim=192)
    >>> actions = torch.randn(8, 4, 2)  # (batch, time, action_dim)
    >>> action_emb = action_encoder(actions)  # (8, 4, 192)
    ```

    forward(*actions: Tensor*) → Tensor[ï](#lightly.models.modules.world_model.conditioning.ActionEncoder.forward "Permalink to this definition")
    :   Encode a batch of action sequences.

        Parameters
        :   **actions** â Actions of shape `(B, T, action_dim)`.

        Returns
        :   Action embeddings of shape `(B, T, output_dim)`.

*class* lightly.models.modules.world\_model.predictor.LatentDynamicsPredictor(*\**, *num\_frames: int*, *input\_dim: int*, *hidden\_dim: int*, *depth: int*, *num\_heads: int*, *output\_dim: int | None = None*, *mlp\_ratio: float = 4.0*, *dropout: float = 0.0*, *conditional: bool = True*, *causal: bool = True*)[ï](#lightly.models.modules.world_model.predictor.LatentDynamicsPredictor "Permalink to this definition")
:   Predicts the next frame embedding from past embeddings and optional actions.

    Warning

    Experimental. The shapes and signatures here may change in a minor
    release while the remaining world model methods are added.

    The predictor is a transformer over a sequence of frame embeddings. With
    `causal=True` frame `t` attends to the frames `0` to `t`, and
    position information is a learned embedding over frames. With
    `conditional=True` (LeWM) the action embedding of frame `t` produces the
    shift, scale and gate parameters of every transformer block for that frame,
    which is the AdaLN-Zero conditioning that LeWM uses. With
    `conditional=False` the predictor takes no actions and its blocks are plain
    transformer blocks â the actionless predictor.

    Reference:
    :   LeWorldModel, 2026, <https://arxiv.org/abs/2603.19312>

    num\_frames[ï](#lightly.models.modules.world_model.predictor.LatentDynamicsPredictor.num_frames "Permalink to this definition")
    :   Maximum number of frames in the context window.

    input\_dim[ï](#lightly.models.modules.world_model.predictor.LatentDynamicsPredictor.input_dim "Permalink to this definition")
    :   Dimension of an input frame embedding.

    output\_dim[ï](#lightly.models.modules.world_model.predictor.LatentDynamicsPredictor.output_dim "Permalink to this definition")
    :   Dimension of a predicted frame embedding.

    conditional[ï](#lightly.models.modules.world_model.predictor.LatentDynamicsPredictor.conditional "Permalink to this definition")
    :   Whether the predictor conditions on actions.

    causal[ï](#lightly.models.modules.world_model.predictor.LatentDynamicsPredictor.causal "Permalink to this definition")
    :   Whether frame `t` attends only to frames `0` to `t`.

    Examples

    ```
    >>> predictor = LatentDynamicsPredictor(
    ...     num_frames=4, input_dim=192, hidden_dim=384, depth=6, num_heads=6
    ... )
    >>> emb = torch.randn(8, 4, 192)  # (batch, time, dim)
    >>> action_emb = torch.randn(8, 4, 192)
    >>> pred = predictor(emb, action_emb=action_emb)  # (8, 4, 192)
    >>> # pred[:, t] is the prediction of emb[:, t + 1]
    >>>
    >>> # An actionless predictor takes no action embeddings:
    >>> predictor = LatentDynamicsPredictor(
    ...     num_frames=4,
    ...     input_dim=192,
    ...     hidden_dim=384,
    ...     depth=6,
    ...     num_heads=6,
    ...     conditional=False,
    ... )
    >>> pred = predictor(emb)  # (8, 4, 192)
    ```

    forward(*embeddings: Tensor*, *action\_emb: torch.Tensor | None = None*) → Tensor[ï](#lightly.models.modules.world_model.predictor.LatentDynamicsPredictor.forward "Permalink to this definition")
    :   Predict the next frame embedding for every frame in the context.

        Parameters
        :   * **embeddings** â Frame embeddings of shape `(B, T, input_dim)`.
            * **action\_emb** â Action embeddings of shape `(B, T, input_dim)`, required when
              the predictor is conditional and `None` otherwise.

              `action_emb[:, t]` is the action taken **at** frame `t`,
              which leads to frame `t + 1`. A shape check cannot catch a
              phase error here, so a training step reads:

              ```
              predicted = predictor(emb[:, :-1], action_emb=act[:, :-1])
              target = emb[:, 1:]
              ```

        Returns
        :   Predicted embeddings of shape `(B, T, output_dim)`. Entry `t`
            predicts the frame embedding at `t + 1`, so the last entry has no
            target inside the clip.

    rollout(*embeddings: Tensor*, *action\_emb: torch.Tensor | None = None*, *steps: int = 1*) → Tensor[ï](#lightly.models.modules.world_model.predictor.LatentDynamicsPredictor.rollout "Permalink to this definition")
    :   Roll the dynamics forward in latent space.

        The predictor consumes `embeddings` as context and then feeds its own
        predictions back as input for `steps` further frames. The context
        window slides, so the predictor never sees more than `num_frames`
        frames at a time. This is the operation that a planner calls to score
        candidate action sequences.

        Parameters
        :   * **embeddings** â Context embeddings of shape `(B, T_ctx, input_dim)`.
            * **action\_emb** â Action embeddings of shape `(B, T_ctx + steps - 1, input_dim)`,
              required when the predictor is conditional and `None` otherwise.
            * **steps** â Number of frames to predict beyond the context.

        Returns
        :   The predicted embeddings of shape `(B, steps, output_dim)`.

*class* lightly.models.modules.world\_model.predictor.PredictorBlock(*\**, *hidden\_dim: int*, *num\_heads: int*, *mlp\_ratio: float*, *dropout: float*, *conditional: bool = True*)[ï](#lightly.models.modules.world_model.predictor.PredictorBlock "Permalink to this definition")
:   Transformer block with optional AdaLN-Zero conditioning.

    Warning

    Experimental. This block may change in a minor release.

    With `conditional=True` the block follows the AdaLN-Zero scheme of DiT: a
    per-timestep conditioning embedding `cond` produces the shift, scale and
    gate parameters, and the gate projections start at zero so the block is an
    identity at initialization. `cond` is opaque â an action embedding for
    LeWM, a diffusion timestep or a goal embedding for another method.

    With `conditional=False` the block is a plain pre-norm transformer block
    that ignores `cond`, which is the actionless / unconditional predictor.

    forward(*x: Tensor*, *attn\_mask: torch.Tensor | None = None*, *cond: torch.Tensor | None = None*) → Tensor[ï](#lightly.models.modules.world_model.predictor.PredictorBlock.forward "Permalink to this definition")
    :   Define the computation performed at every call.

        Should be overridden by all subclasses.

        Note

        Although the recipe for forward pass needs to be defined within
        this function, one should call the `Module` instance afterwards
        instead of this since the former takes care of running the
        registered hooks while the latter silently ignores them.

*class* lightly.models.modules.world\_model.predictor.AdaLNZero(*hidden\_dim: int*)[ï](#lightly.models.modules.world_model.predictor.AdaLNZero "Permalink to this definition")
:   AdaLN-Zero conditioning projection.

    Maps a conditioning embedding of shape `(..., hidden_dim)` to the six
    per-sublayer modulation parameters (shift, scale and gate for the attention
    and the MLP sublayers), returned concatenated as `(..., 6 * hidden_dim)`;
    the caller splits them with `chunk(6, dim=-1)`. The projection is
    zero-initialized, so a block conditioned by it is the identity at
    initialization (AdaLN-Zero).

    `AdaLNZero` subclasses `Sequential` so the linear layer
    stays at child index `1`, which keeps the parameter names stable.

    Warning

    Experimental. This module may change in a minor release.

<a id="installed-api-introspected"></a>

## Installed Package API & Signatures (Introspected)

**Installed Version:** `1.6.0`  
**Local Package Path:** `C:\Users\emilb\Documents\GitHub\RayLabel\.pixi\envs\default\Lib\site-packages\lightly`

<a id="introspect-lightly"></a>
### `lightly`

```python
lightly: Initialize self.  See help(type(self)) for accurate signature.
```

Lightly is a computer vision framework for self-supervised learning.

With Lightly you can train deep learning models using
self-supervision. This means, that you don't require
any labels to train a model. Lightly has been built
to help you understand and work with large unlabeled datasets.
It is built on top of PyTorch and therefore fully compatible
with other frameworks such as Fast.ai.

<a id="introspect-lightly-loss-dinoloss"></a>
### `lightly.loss.DINOLoss`

```python
lightly.loss.DINOLoss(output_dim: 'int' = 65536, warmup_teacher_temp: 'float' = 0.04, teacher_temp: 'float' = 0.04, warmup_teacher_temp_epochs: 'int' = 30, student_temp: 'float' = 0.1, center_momentum: 'float' = 0.9, center_mode: 'str' = 'mean') -> 'None'
```

Implementation of the loss described in 'Emerging Properties in
    Self-Supervised Vision Transformers'. [0]

    This implementation follows the code published by the authors. [1]
    It supports global and local image crops. A linear warmup schedule for the
    teacher temperature is implemented to stabilize training at the beginning.
    Centering is applied to the teacher output to avoid model collapse.

**Key Attributes & Methods:**

- `T_destination`
- `add_module(self, name: str, module: Optional[ForwardRef('Module')]) -> None`
- `apply(self, fn: collections.abc.Callable[['Module'], None]) -> Self`
- `bfloat16(self) -> Self`
- `buffers(self, recurse: bool = True) -> collections.abc.Iterator[torch.Tensor]`
- `call_super_init`
- `children(self) -> collections.abc.Iterator['Module']`
- `compile(self, *args, **kwargs) -> None`
- `cpu(self) -> Self`
- `cuda(self, device: int | torch.device | None = None) -> Self`
- `double(self) -> Self`
- `dump_patches`
- `eval(self) -> Self`
- `extra_repr(self) -> str`
- `float(self) -> Self`
- `forward(self, teacher_out: 'list[Tensor]', student_out: 'list[Tensor]', teacher_temp: 'float | None' = None, epoch: 'int | None' = None) -> 'Tensor'`
- `get_buffer(self, target: str) -> torch.Tensor`
- `get_extra_state(self) -> Any`
- `get_parameter(self, target: str) -> torch.nn.parameter.Parameter`
- `get_submodule(self, target: str) -> 'Module'`


<a id="introspect-lightly-loss-ntxentloss"></a>
### `lightly.loss.NTXentLoss`

```python
lightly.loss.NTXentLoss(temperature: float = 0.5, memory_bank_size: Union[int, Sequence[int]] = 0, gather_distributed: bool = False)
```

Implementation of the Contrastive Cross Entropy Loss.

    This implementation follows the SimCLR[0] paper. If you enable the memory
    bank by setting the `memory_bank_size` value > 0 the loss behaves like
    the one described in the MoCo[1] paper.

    - [0] SimCLR, 2020, https://arxiv.org/abs/2002.05709
    - [1] MoCo, 2020, https://arxiv.org/abs/1911.05722

**Key Attributes & Methods:**

- `T_destination`
- `add_module(self, name: str, module: Optional[ForwardRef('Module')]) -> None`
- `apply(self, fn: collections.abc.Callable[['Module'], None]) -> Self`
- `bfloat16(self) -> Self`
- `buffers(self, recurse: bool = True) -> collections.abc.Iterator[torch.Tensor]`
- `call_super_init`
- `children(self) -> collections.abc.Iterator['Module']`
- `compile(self, *args, **kwargs) -> None`
- `cpu(self) -> Self`
- `cuda(self, device: int | torch.device | None = None) -> Self`
- `double(self) -> Self`
- `dump_patches`
- `eval(self) -> Self`
- `extra_repr(self) -> str`
- `float(self) -> Self`
- `forward(self, out0: torch.Tensor, out1: torch.Tensor) -> torch.Tensor`
- `get_buffer(self, target: str) -> torch.Tensor`
- `get_extra_state(self) -> Any`
- `get_parameter(self, target: str) -> torch.nn.parameter.Parameter`
- `get_submodule(self, target: str) -> 'Module'`


<a id="introspect-lightly-models-modules-dinoprojectionhead"></a>
### `lightly.models.modules.DINOProjectionHead`

```python
lightly.models.modules.DINOProjectionHead(input_dim: int = 2048, hidden_dim: int = 2048, bottleneck_dim: int = 256, output_dim: int = 65536, batch_norm: bool = False, freeze_last_layer: int = -1, norm_last_layer: bool = True)
```

Projection head used in DINO.

    "The projection head consists of a 3-layer multi-layer perceptron (MLP)
    with hidden dimension 2048 followed by l2 normalization and a weight
    normalized fully connected layer with K dimensions, which is similar to the
    design from SwAV [1]." [0]

    - [0]: DINO, 2021, https://arxiv.org/abs/2104.14294

**Key Attributes & Methods:**

- `T_destination`
- `add_module(self, name: str, module: Optional[ForwardRef('Module')]) -> None`
- `apply(self, fn: collections.abc.Callable[['Module'], None]) -> Self`
- `bfloat16(self) -> Self`
- `buffers(self, recurse: bool = True) -> collections.abc.Iterator[torch.Tensor]`
- `call_super_init`
- `cancel_last_layer_gradients(self, current_epoch: int) -> None`
- `children(self) -> collections.abc.Iterator['Module']`
- `compile(self, *args, **kwargs) -> None`
- `cpu(self) -> Self`
- `cuda(self, device: int | torch.device | None = None) -> Self`
- `double(self) -> Self`
- `dump_patches`
- `eval(self) -> Self`
- `extra_repr(self) -> str`
- `float(self) -> Self`
- `forward(self, x: torch.Tensor) -> torch.Tensor`
- `get_buffer(self, target: str) -> torch.Tensor`
- `get_extra_state(self) -> Any`
- `get_parameter(self, target: str) -> torch.nn.parameter.Parameter`


<a id="introspect-lightly-models-modules-simclrprojectionhead"></a>
### `lightly.models.modules.SimCLRProjectionHead`

```python
lightly.models.modules.SimCLRProjectionHead(input_dim: int = 2048, hidden_dim: int = 2048, output_dim: int = 128, num_layers: int = 2, batch_norm: bool = True)
```

Projection head used for SimCLR.

    "We use a MLP with one hidden layer to obtain zi = g(h) = W_2 * σ(W_1 * h)
    where σ is a ReLU non-linearity." [0]

    "We use a 3-layer MLP projection head on top of a ResNet encoder." [1]

    - [0] SimCLR v1, 2020, https://arxiv.org/abs/2002.05709

**Key Attributes & Methods:**

- `T_destination`
- `add_module(self, name: str, module: Optional[ForwardRef('Module')]) -> None`
- `apply(self, fn: collections.abc.Callable[['Module'], None]) -> Self`
- `bfloat16(self) -> Self`
- `buffers(self, recurse: bool = True) -> collections.abc.Iterator[torch.Tensor]`
- `call_super_init`
- `children(self) -> collections.abc.Iterator['Module']`
- `compile(self, *args, **kwargs) -> None`
- `cpu(self) -> Self`
- `cuda(self, device: int | torch.device | None = None) -> Self`
- `double(self) -> Self`
- `dump_patches`
- `eval(self) -> Self`
- `extra_repr(self) -> str`
- `float(self) -> Self`
- `forward(self, x: torch.Tensor) -> torch.Tensor`
- `get_buffer(self, target: str) -> torch.Tensor`
- `get_extra_state(self) -> Any`
- `get_parameter(self, target: str) -> torch.nn.parameter.Parameter`
- `get_submodule(self, target: str) -> 'Module'`

