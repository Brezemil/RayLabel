# ultralytics — local API reference


<a id="https-docs-ultralytics-com-models-yolo11"></a>

## Source: https://docs.ultralytics.com/models/yolo11/

# Ultralytics YOLO11[#](#ultralytics-yolo11)

[YOLO11

ultralytics

public11

Released September 2024. Current stable release and the recommended choice for all use cases. Best balance of speed, accuracy, and ease of use across all vision tasks.

1725 models1 GBMay 21, 2026

yolo11x-obbyolo11m-obbyolo11n-obb+22](https://platform.ultralytics.com/ultralytics/yolo11?utm_source=docs&utm_medium=card)

## Overview[#](#overview)

YOLO11 was released by Ultralytics on September 27, 2024, delivering excellent [accuracy](https://www.ultralytics.com/glossary/accuracy), speed, and efficiency. Building upon the impressive advancements of previous YOLO versions, YOLO11 introduces significant improvements in architecture and training methods, making it a versatile choice for a wide range of [computer vision](https://www.ultralytics.com/glossary/computer-vision-cv) tasks. For the latest Ultralytics model with end-to-end NMS-free inference and optimized edge deployment, see [YOLO26](/models/yolo26).

![Ultralytics YOLO11 Comparison Plots](https://raw.githubusercontent.com/ultralytics/assets/refs/heads/main/yolo/performance-comparison.png)

![](https://i.ytimg.com/vi_webp/-JXwa-WlkU8/maxresdefault.webp)
  
**Watch:** How to Use Ultralytics YOLO11 for Object Detection and Tracking | How to Benchmark | YOLO11 RELEASED🚀

Try on Ultralytics Platform

Explore and run YOLO11 models directly on [Ultralytics Platform](https://platform.ultralytics.com/ultralytics/yolo11).

## Key Features[#](#key-features)

* **Enhanced Feature Extraction:** YOLO11 employs an improved [backbone](https://www.ultralytics.com/glossary/backbone) and neck architecture, which enhances [feature extraction](https://www.ultralytics.com/glossary/feature-extraction) capabilities for more precise object detection and complex task performance.
* **Optimized for Efficiency and Speed:** YOLO11 introduces refined architectural designs and optimized training pipelines, delivering faster processing speeds and maintaining an optimal balance between accuracy and performance.
* **Greater Accuracy with Fewer Parameters:** With advancements in model design, YOLO11m achieves a higher [mean Average Precision](https://www.ultralytics.com/glossary/mean-average-precision-map) (mAP) on the COCO dataset while using 22% fewer parameters than YOLOv8m, making it computationally efficient without compromising accuracy.
* **Adaptability Across Environments:** YOLO11 can be seamlessly deployed across various environments, including edge devices, cloud platforms, and systems supporting NVIDIA GPUs, ensuring maximum flexibility.
* **Broad Range of Supported Tasks:** Whether it's object detection, instance segmentation, image classification, pose estimation, or oriented object detection (OBB), YOLO11 is designed to cater to a diverse set of computer vision challenges.

## Supported Tasks and Modes[#](#supported-tasks-and-modes)

YOLO11 builds upon the versatile model range established by earlier Ultralytics YOLO releases, offering enhanced support across various computer vision tasks:

| Model | Filenames | Task | Training | Validation | Inference | Export |
| --- | --- | --- | --- | --- | --- | --- |
| YOLO11 | `yolo11n.pt` `yolo11s.pt` `yolo11m.pt` `yolo11l.pt` `yolo11x.pt` | [Detection](/tasks/detect) | ✅ | ✅ | ✅ | ✅ |
| YOLO11-seg | `yolo11n-seg.pt` `yolo11s-seg.pt` `yolo11m-seg.pt` `yolo11l-seg.pt` `yolo11x-seg.pt` | [Instance Segmentation](/tasks/segment) | ✅ | ✅ | ✅ | ✅ |
| YOLO11-cls | `yolo11n-cls.pt` `yolo11s-cls.pt` `yolo11m-cls.pt` `yolo11l-cls.pt` `yolo11x-cls.pt` | [Classification](/tasks/classify) | ✅ | ✅ | ✅ | ✅ |
| YOLO11-pose | `yolo11n-pose.pt` `yolo11s-pose.pt` `yolo11m-pose.pt` `yolo11l-pose.pt` `yolo11x-pose.pt` | [Pose/Keypoints](/tasks/pose) | ✅ | ✅ | ✅ | ✅ |
| YOLO11-obb | `yolo11n-obb.pt` `yolo11s-obb.pt` `yolo11m-obb.pt` `yolo11l-obb.pt` `yolo11x-obb.pt` | [Oriented Detection](/tasks/obb) | ✅ | ✅ | ✅ | ✅ |

This table provides an overview of the YOLO11 model variants, showcasing their applicability in specific tasks and compatibility with operational modes such as Inference, Validation, Training, and Export. This flexibility makes YOLO11 suitable for a wide range of applications in computer vision, from real-time detection to complex segmentation tasks.

## Performance Metrics[#](#performance-metrics)

Performance

Detection (COCO)Segmentation (COCO)Classification (ImageNet)Pose (COCO)OBB (DOTAv1)

See [Detection Docs](/tasks/detect) for usage examples with these models trained on [COCO](/datasets/detect/coco), which include 80 pretrained classes.

| Model | size (pixels) | mAPval 50-95 | Speed CPU ONNX (ms) | Speed T4 TensorRT10 (ms) | params (M) | FLOPs (B) |
| --- | --- | --- | --- | --- | --- | --- |
| [YOLO11n](https://platform.ultralytics.com/ultralytics/yolo11/yolo11n) | 640 | 39.5 | **56.1 ± 0.8** | **1.5 ± 0.0** | **2.6** | **6.5** |
| [YOLO11s](https://platform.ultralytics.com/ultralytics/yolo11/yolo11s) | 640 | 47.0 | 90.0 ± 1.2 | 2.5 ± 0.0 | 9.4 | 21.6 |
| [YOLO11m](https://platform.ultralytics.com/ultralytics/yolo11/yolo11m) | 640 | 51.5 | 183.2 ± 2.0 | 4.7 ± 0.1 | 20.1 | 68.1 |
| [YOLO11l](https://platform.ultralytics.com/ultralytics/yolo11/yolo11l) | 640 | 53.4 | 238.6 ± 1.4 | 6.2 ± 0.1 | 25.3 | 87.2 |
| [YOLO11x](https://platform.ultralytics.com/ultralytics/yolo11/yolo11x) | 640 | **54.7** | 462.8 ± 6.7 | 11.3 ± 0.2 | 56.9 | 195.3 |

## Usage Examples[#](#usage-examples)

This section provides simple YOLO11 training and inference examples. For full documentation on these and other [modes](/modes), see the [Predict](/modes/predict), [Train](/modes/train), [Val](/modes/val), and [Export](/modes/export) docs pages.

Note that the example below is for YOLO11 [Detect](/tasks/detect) models for [object detection](https://www.ultralytics.com/glossary/object-detection). For additional supported tasks, see the [Segment](/tasks/segment), [Classify](/tasks/classify), [Pose](/tasks/pose), and [OBB](/tasks/obb) docs.

Example

PythonCLI

[PyTorch](https://www.ultralytics.com/glossary/pytorch) pretrained `*.pt` models as well as configuration `*.yaml` files can be passed to the `YOLO()` class to create a model instance in Python:

```
from ultralytics import YOLO

# Load a COCO-pretrained YOLO11n model
model = YOLO("yolo11n.pt")

# Train the model on the COCO8 example dataset for 100 epochs
results = model.train(data="coco8.yaml", epochs=100, imgsz=640)

# Run inference with the YOLO11n model on the 'bus.jpg' image
results = model("path/to/bus.jpg")
```

## Citations and Acknowledgments[#](#citations-and-acknowledgments)

Ultralytics YOLO11 Publication

Ultralytics has not published a formal research paper for YOLO11 due to the rapidly evolving nature of the models. We focus on advancing the technology and making it easier to use, rather than producing static documentation. For the most up-to-date information on YOLO architecture, features, and usage, please refer to our [GitHub repository](https://github.com/ultralytics/ultralytics) and [documentation](/).

If you use YOLO11 or any other software from this repository in your work, please cite it using the following format:

Citation

BibTeX

```
@software{yolo11_ultralytics,
  author = {Glenn Jocher and Jing Qiu},
  title = {Ultralytics YOLO11},
  version = {11.0.0},
  year = {2024},
  url = {https://github.com/ultralytics/ultralytics},
  orcid = {0000-0001-5950-6979, 0000-0003-3783-7069},
  license = {AGPL-3.0}
}
```

Please note that the DOI is pending and will be added to the citation once it is available. YOLO11 models are provided under [AGPL-3.0](https://github.com/ultralytics/ultralytics/blob/main/LICENSE) and [Enterprise](https://www.ultralytics.com/license) licenses.

## FAQ[#](#faq)

{"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":"What are the key improvements in Ultralytics YOLO11 compared to YOLOv8?","acceptedAnswer":{"@type":"Answer","text":"Ultralytics YOLO11 introduces several significant advancements over YOLOv8. Key improvements include: Enhanced Feature Extraction: YOLO11 employs an improved backbone and neck architecture, enhancing feature extraction capabilities for more precise object detection. Optimized Efficiency and Speed: Refined architectural designs and optimized training pipelines deliver faster processing speeds while maintaining a balance between accuracy and performance. Greater Accuracy with Fewer Parameters: YOLO11m achieves higher mean Average Precision (mAP) on the COCO dataset with 22% fewer parameters than YOLOv8m, making it computationally efficient without compromising accuracy. Adaptability Across Environments: YOLO11 can be deployed across various environments, including edge devices, cloud platforms, and systems supporting NVIDIA GPUs. Broad Range of Supported Tasks: YOLO11 supports diverse computer vision tasks such as object detection, instance segmentation, image classification, pose estimation, and oriented object detection (OBB)."}},{"@type":"Question","name":"How do I train a YOLO11 model for object detection?","acceptedAnswer":{"@type":"Answer","text":"Training a YOLO11 model for object detection can be done using Python or CLI commands. Below are examples for both methods: For more detailed instructions, refer to the Train documentation."}},{"@type":"Question","name":"What tasks can YOLO11 models perform?","acceptedAnswer":{"@type":"Answer","text":"YOLO11 models are versatile and support a wide range of computer vision tasks, including: Object Detection: Identifying and locating objects within an image. Instance Segmentation: Detecting objects and delineating their boundaries. Image Classification: Categorizing images into predefined classes. Pose Estimation: Detecting and tracking keypoints on human bodies. Oriented Object Detection (OBB): Detecting objects with rotation for higher precision. For more information on each task, see the Detection, Instance Segmentation, Classification, Pose Estimation, and Oriented Detection documentation."}},{"@type":"Question","name":"How does YOLO11 achieve greater accuracy with fewer parameters?","acceptedAnswer":{"@type":"Answer","text":"YOLO11 achieves greater accuracy with fewer parameters through advancements in model design and optimization techniques. The improved architecture allows for efficient feature extraction and processing, resulting in higher mean Average Precision (mAP) on datasets like COCO while using 22% fewer parameters than YOLOv8m. This makes YOLO11 computationally efficient without compromising on accuracy, making it suitable for deployment on resource-constrained devices."}},{"@type":"Question","name":"Can YOLO11 be deployed on edge devices?","acceptedAnswer":{"@type":"Answer","text":"Yes, YOLO11 is designed for adaptability across various environments, including edge devices. Its optimized architecture and efficient processing capabilities make it suitable for deployment on edge devices, cloud platforms, and systems supporting NVIDIA GPUs. This flexibility ensures that YOLO11 can be used in diverse applications, from real-time detection on mobile devices to complex segmentation tasks in cloud environments. For more details on deployment options, refer to the Export documentation."}}]}

* ### What are the key improvements in Ultralytics YOLO11 compared to YOLOv8?

  Ultralytics YOLO11 introduces several significant advancements over YOLOv8. Key improvements include:

  + **Enhanced Feature Extraction:** YOLO11 employs an improved backbone and neck architecture, enhancing [feature extraction](https://www.ultralytics.com/glossary/feature-extraction) capabilities for more precise object detection.
  + **Optimized Efficiency and Speed:** Refined architectural designs and optimized training pipelines deliver faster processing speeds while maintaining a balance between accuracy and performance.
  + **Greater Accuracy with Fewer Parameters:** YOLO11m achieves higher mean Average [Precision](https://www.ultralytics.com/glossary/precision) (mAP) on the COCO dataset with 22% fewer parameters than YOLOv8m, making it computationally efficient without compromising accuracy.
  + **Adaptability Across Environments:** YOLO11 can be deployed across various environments, including edge devices, cloud platforms, and systems supporting NVIDIA GPUs.
  + **Broad Range of Supported Tasks:** YOLO11 supports diverse computer vision tasks such as object detection, [instance segmentation](https://www.ultralytics.com/glossary/instance-segmentation), image classification, pose estimation, and oriented object detection (OBB).
* ### How do I train a YOLO11 model for object detection?

  Training a YOLO11 model for object detection can be done using Python or CLI commands. Below are examples for both methods:

  Example

  PythonCLI

  ```
  from ultralytics import YOLO

  # Load a COCO-pretrained YOLO11n model
  model = YOLO("yolo11n.pt")

  # Train the model on the COCO8 example dataset for 100 epochs
  results = model.train(data="coco8.yaml", epochs=100, imgsz=640)
  ```

  For more detailed instructions, refer to the [Train](/modes/train) documentation.
* ### What tasks can YOLO11 models perform?

  YOLO11 models are versatile and support a wide range of computer vision tasks, including:

  + **Object Detection:** Identifying and locating objects within an image.
  + **Instance Segmentation:** Detecting objects and delineating their boundaries.
  + **[Image Classification](https://www.ultralytics.com/glossary/image-classification):** Categorizing images into predefined classes.
  + **Pose Estimation:** Detecting and tracking keypoints on human bodies.
  + **Oriented Object Detection (OBB):** Detecting objects with rotation for higher precision.

  For more information on each task, see the [Detection](/tasks/detect), [Instance Segmentation](/tasks/segment), [Classification](/tasks/classify), [Pose Estimation](/tasks/pose), and [Oriented Detection](/tasks/obb) documentation.
* ### How does YOLO11 achieve greater accuracy with fewer parameters?

  YOLO11 achieves greater accuracy with fewer parameters through advancements in model design and optimization techniques. The improved architecture allows for efficient feature extraction and processing, resulting in higher mean Average Precision (mAP) on datasets like COCO while using 22% fewer parameters than YOLOv8m. This makes YOLO11 computationally efficient without compromising on accuracy, making it suitable for deployment on resource-constrained devices.
* ### Can YOLO11 be deployed on edge devices?

  Yes, YOLO11 is designed for adaptability across various environments, including edge devices. Its optimized architecture and efficient processing capabilities make it suitable for deployment on edge devices, cloud platforms, and systems supporting NVIDIA GPUs. This flexibility ensures that YOLO11 can be used in diverse applications, from real-time detection on mobile devices to complex segmentation tasks in cloud environments. For more details on deployment options, refer to the [Export](/modes/export) documentation.

Contributors

[GLglenn-jocher19](https://github.com/glenn-jocher)[RIRizwanMunawar5](https://github.com/RizwanMunawar)[RAraimbekovm3](https://github.com/raimbekovm)[LALaughing-q3](https://github.com/Laughing-q)[PDpderrenger3](https://github.com/pderrenger)[Y-Y-T-G1](https://github.com/Y-T-G)[FRfrancesco-mttl1](https://github.com/francesco-mttl)

Created Sep 30, 2024Updated 4 days ago

## Comments

[Previous

YOLO12 Attention-Centric Object Detection](/models/yolo12)[Next

YOLOv10 NMS-Free Object Detection](/models/yolov10)

<a id="https-docs-ultralytics-com-reference-nn-tasks"></a>

## Source: https://docs.ultralytics.com/reference/nn/tasks/

# Reference for `ultralytics/nn/tasks.py`[#](#reference-for-ultralyticsnntaskspy)

Improvements

This page is sourced from <https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py>. Have an improvement or example to add? Open a [Pull Request](https://docs.ultralytics.com/help/contributing) — thank you! 🙏

  

Summary

ClassesPropertiesMethodsFunctions

* [`BaseModel`](#ultralytics.nn.tasks.BaseModel)
* [`DetectionModel`](#ultralytics.nn.tasks.DetectionModel)
* [`OBBModel`](#ultralytics.nn.tasks.OBBModel)
* [`SegmentationModel`](#ultralytics.nn.tasks.SegmentationModel)
* [`SemanticSegmentationModel`](#ultralytics.nn.tasks.SemanticSegmentationModel)
* [`PoseModel`](#ultralytics.nn.tasks.PoseModel)
* [`DepthModel`](#ultralytics.nn.tasks.DepthModel)
* [`ClassificationModel`](#ultralytics.nn.tasks.ClassificationModel)
* [`RTDETRDetectionModel`](#ultralytics.nn.tasks.RTDETRDetectionModel)
* [`WorldModel`](#ultralytics.nn.tasks.WorldModel)
* [`YOLOEModel`](#ultralytics.nn.tasks.YOLOEModel)
* [`YOLOESegModel`](#ultralytics.nn.tasks.YOLOESegModel)
* [`Ensemble`](#ultralytics.nn.tasks.Ensemble)
* [`_SafeLoad`](#ultralytics.nn.tasks._SafeLoad)

## Class `ultralytics.nn.tasks.BaseModel`[#](#ultralytics.nn.tasks.BaseModel)

```
BaseModel()
```

**Bases:** `torch.nn.Module`

Base class for all YOLO models in the Ultralytics family.

This class provides common functionality for YOLO models including forward pass handling, model fusion, information display, and weight loading capabilities.

**Attributes**

| Name | Type | Description |
| --- | --- | --- |
| `model` | `torch.nn.Sequential` | The neural network model. |
| `save` | `list` | List of layer indices to save outputs from. |
| `stride` | `torch.Tensor` | Model stride values. |

**Methods**

| Name | Description |
| --- | --- |
| [`_apply`](#ultralytics.nn.tasks.BaseModel._apply) | Apply a function to all tensors in the model, including Detect head attributes like stride and anchors. |
| [`_predict_augment`](#ultralytics.nn.tasks.BaseModel._predict_augment) | Perform augmentations on input image x and return augmented inference. |
| [`_predict_once`](#ultralytics.nn.tasks.BaseModel._predict_once) | Perform a forward pass through the network. |
| [`_profile_one_layer`](#ultralytics.nn.tasks.BaseModel._profile_one_layer) | Profile the computation time and FLOPs of a single layer of the model on a given input. |
| [`_remap_cls_by_names`](#ultralytics.nn.tasks.BaseModel._remap_cls_by_names) | Remap pretrained classification head rows to current class order by name. |
| [`forward`](#ultralytics.nn.tasks.BaseModel.forward) | Perform forward pass of the model for either training or inference. |
| [`fuse`](#ultralytics.nn.tasks.BaseModel.fuse) | Fuse Conv/ConvTranspose and BatchNorm layers, and reparameterize RepConv/RepVGGDW for improved efficiency. |
| [`info`](#ultralytics.nn.tasks.BaseModel.info) | Print model information. |
| [`init_criterion`](#ultralytics.nn.tasks.BaseModel.init_criterion) | Initialize the loss criterion for the BaseModel. |
| [`is_fused`](#ultralytics.nn.tasks.BaseModel.is_fused) | Return True once fuse() has nothing left to do. |
| [`load`](#ultralytics.nn.tasks.BaseModel.load) | Load weights into the model. |
| [`loss`](#ultralytics.nn.tasks.BaseModel.loss) | Compute loss. |
| [`predict`](#ultralytics.nn.tasks.BaseModel.predict) | Perform a forward pass through the network. |

**Examples**

Use BaseModel functionality through a subclass

```
>>> model = DetectionModel("yolo26n.yaml")
>>> model.info()  # Display model information
```

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L122-L473)

```
class BaseModel(torch.nn.Module):
    """Base class for all YOLO models in the Ultralytics family.

    This class provides common functionality for YOLO models including forward pass handling, model fusion, information
    display, and weight loading capabilities.

    Attributes:
        model (torch.nn.Sequential): The neural network model.
        save (list): List of layer indices to save outputs from.
        stride (torch.Tensor): Model stride values.

    Methods:
        forward: Perform forward pass for training or inference.
        predict: Perform inference on input tensor.
        fuse: Fuse Conv/BatchNorm layers and reparameterize for optimization.
        info: Print model information.
        load: Load weights into the model.
        loss: Compute loss for training.

    Examples:
        Use BaseModel functionality through a subclass
        >>> model = DetectionModel("yolo26n.yaml")
        >>> model.info()  # Display model information
    """
```

  

### Method `ultralytics.nn.tasks.BaseModel._apply`[#](#ultralytics.nn.tasks.BaseModel._apply)

```
def _apply(self, fn)
```

Apply a function to all tensors in the model, including Detect head attributes like stride and anchors.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `fn` | `function` | The function to apply to the model. | *required* |

**Returns**

| Type | Description |
| --- | --- |
| `BaseModel` | An updated BaseModel object. |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L305-L325)

```
def _apply(self, fn):
    """Apply a function to all tensors in the model, including Detect head attributes like stride and anchors.

    Args:
        fn (function): The function to apply to the model.

    Returns:
        (BaseModel): An updated BaseModel object.
    """
    super()._apply(fn)
    m = self.model[-1]  # Detect()
    if isinstance(
        m, Detect
    ):  # includes all Detect subclasses like Segment, Pose, OBB, WorldDetect, YOLOEDetect, YOLOESegment
        m.stride = fn(m.stride)
        m.anchors = fn(m.anchors)
        m.strides = fn(m.strides)
    elif isinstance(m, RTDETRDecoder):
        m.anchors = fn(m.anchors)
        m.valid_mask = fn(m.valid_mask)
    return self
```

  

### Method `ultralytics.nn.tasks.BaseModel._predict_augment`[#](#ultralytics.nn.tasks.BaseModel._predict_augment)

```
def _predict_augment(self, x)
```

Perform augmentations on input image x and return augmented inference.

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L210-L216)

```
def _predict_augment(self, x):
    """Perform augmentations on input image x and return augmented inference."""
    LOGGER.warning(
        f"{self.__class__.__name__} does not support 'augment=True' prediction. "
        f"Reverting to single-scale prediction."
    )
    return self._predict_once(x)
```

  

### Method `ultralytics.nn.tasks.BaseModel._predict_once`[#](#ultralytics.nn.tasks.BaseModel._predict_once)

```
def _predict_once(self, x, profile=False, embed=None)
```

Perform a forward pass through the network.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `x` | `torch.Tensor` | The input tensor to the model. | *required* |
| `profile` | `bool` | Print the computation time of each layer if True. | `False` |
| `embed` | `list, optional` | A list of layer indices to return embeddings from. | `None` |

**Returns**

| Type | Description |
| --- | --- |
| `torch.Tensor | tuple[torch.Tensor, ...]` | The last output of the model, or per-image embedding vectors if `embed` is given. |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L182-L208)

```
def _predict_once(self, x, profile=False, embed=None):
    """Perform a forward pass through the network.

    Args:
        x (torch.Tensor): The input tensor to the model.
        profile (bool): Print the computation time of each layer if True.
        embed (list, optional): A list of layer indices to return embeddings from.

    Returns:
        (torch.Tensor | tuple[torch.Tensor, ...]): The last output of the model, or per-image embedding vectors if
            `embed` is given.
    """
    y, dt, embeddings = [], [], []  # outputs
    embed = frozenset(embed) if embed else {-1}
    max_idx = max(embed)
    for m in self.model:
        if m.f != -1:  # if not from previous layer
            x = y[m.f] if isinstance(m.f, int) else [x if j == -1 else y[j] for j in m.f]  # from earlier layers
        if profile:
            self._profile_one_layer(m, x, dt)
        x = m(x)  # run
        y.append(x if m.i in self.save else None)  # save output
        if m.i in embed:
            embeddings.append(torch.nn.functional.adaptive_avg_pool2d(x, (1, 1)).squeeze(-1).squeeze(-1))  # flatten
            if m.i == max_idx:
                return torch.unbind(torch.cat(embeddings, 1), dim=0)
    return x
```

  

### Method `ultralytics.nn.tasks.BaseModel._profile_one_layer`[#](#ultralytics.nn.tasks.BaseModel._profile_one_layer)

```
def _profile_one_layer(self, m, x, dt)
```

Profile the computation time and FLOPs of a single layer of the model on a given input.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `m` | `torch.nn.Module` | The layer to be profiled. | *required* |
| `x` | `torch.Tensor` | The input data to the layer. | *required* |
| `dt` | `list` | A list to store the computation time of the layer. | *required* |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L218-L242)

```
def _profile_one_layer(self, m, x, dt):
    """Profile the computation time and FLOPs of a single layer of the model on a given input.

    Args:
        m (torch.nn.Module): The layer to be profiled.
        x (torch.Tensor): The input data to the layer.
        dt (list): A list to store the computation time of the layer.
    """
    try:
        import thop
    except ImportError:
        thop = None  # conda support without 'ultralytics-thop' installed

    c = m == self.model[-1] and isinstance(x, list)  # is final layer list, copy input as inplace fix
    flops = thop.profile(m, inputs=[x.copy() if c else x], verbose=False)[0] / 1e9 * 2 if thop else 0
    device = next(self.parameters()).device
    t = time_sync(device)
    for _ in range(10):
        m(x.copy() if c else x)
    dt.append((time_sync(device) - t) * 100)
    if m == self.model[0]:
        LOGGER.info(f"{'time (ms)':>10s} {'GFLOPs':>10s} {'params':>10s}  module")
    LOGGER.info(f"{dt[-1]:10.2f} {flops:10.2f} {m.np:10.0f}  {m.type}")
    if c:
        LOGGER.info(f"{sum(dt):10.2f} {'-':>10s} {'-':>10s}  Total")
```

  

### Method `ultralytics.nn.tasks.BaseModel._remap_cls_by_names`[#](#ultralytics.nn.tasks.BaseModel._remap_cls_by_names)

```
def _remap_cls_by_names(self, csd: dict[str, torch.Tensor], src_model: torch.nn.Module, verbose: bool = True)
```

Remap pretrained classification head rows to current class order by name.

Copies rows from pretrained cls layers into the current model's state\_dict where the destination class name matches a source class name (case-insensitive, whitespace-stripped). Useful when fine-tuning across datasets with overlapping classes, whether the class counts differ (e.g. Objects365 -> COCO) or match but the class order differs. Mutates the destination tensors in-place via state\_dict references; matched cls tensors are removed from `csd` so the subsequent intersect\_dicts skips them.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `csd` | `dict` | Pretrained checkpoint state\_dict (will be mutated). | *required* |
| `src_model` | `torch.nn.Module` | Pretrained module, used to read `.names` and `.nc`. | *required* |
| `verbose` | `bool` | Log mapping summary. | `True` |

**Returns**

| Type | Description |
| --- | --- |
| `int` | Number of cls tensors remapped (counted toward "Transferred" log line). |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L383-L451)

```
def _remap_cls_by_names(self, csd: dict[str, torch.Tensor], src_model: torch.nn.Module, verbose: bool = True):
    """Remap pretrained classification head rows to current class order by name.

    Copies rows from pretrained cls layers into the current model's state_dict where the destination class name
    matches a source class name (case-insensitive, whitespace-stripped). Useful when fine-tuning across datasets
    with overlapping classes, whether the class counts differ (e.g. Objects365 -> COCO) or match but the class
    order differs. Mutates the destination tensors in-place via state_dict references; matched cls tensors are
    removed from `csd` so the subsequent intersect_dicts skips them.

    Args:
        csd (dict): Pretrained checkpoint state_dict (will be mutated).
        src_model (torch.nn.Module): Pretrained module, used to read `.names` and `.nc`.
        verbose (bool): Log mapping summary.

    Returns:
        (int): Number of cls tensors remapped (counted toward "Transferred" log line).
    """
    src_names = getattr(src_model, "names", None)
    tgt_names = getattr(self, "names", None)
    if not (isinstance(src_names, dict) and isinstance(tgt_names, dict)):
        return 0
    src_nc, tgt_nc = len(src_names), len(tgt_names)

    def _norm(s):
        return str(s).strip().lower()

    # Skip default placeholder names {0:"0", 1:"1", ...} (also catches empty dicts) — nothing to match on
    if any(all(str(k) == str(v) for k, v in n.items()) for n in (src_names, tgt_names)):
        return 0

    src_lookup = {_norm(v): k for k, v in src_names.items()}
    idx = torch.tensor([src_lookup.get(_norm(tgt_names.get(k)), -1) for k in range(tgt_nc)], dtype=torch.long)
    n_match = int((idx >= 0).sum())
    # Skip if nothing matches, or class names already share order and count (intersect_dicts copies directly)
    if n_match == 0 or (src_nc == tgt_nc and torch.equal(idx, torch.arange(tgt_nc))):
        return 0

    valid = idx >= 0
    state_dict = self.state_dict()

    # Only remap class-logit convs, never other tensors that happen to share the class dimension.
    cls_keys = set()
    for name, m in self.named_modules():
        if isinstance(m, Detect):
            branches = {
                f"{attr}.{i}": seq
                for attr in ("cv3", "one2one_cv3")
                for i, seq in enumerate(getattr(m, attr, None) or ())
            }
            branches["proto.semseg"] = getattr(getattr(m, "proto", None), "semseg", None)
        elif isinstance(m, SemanticSegment):
            branches = {"classifier": m.classifier, "aux_head": m.aux_head}
        else:
            continue
        for prefix, seq in branches.items():
            if seq is not None and getattr(seq[-1], "out_channels", None) == tgt_nc:
                cls_keys.update(f"{name}.{prefix}.{len(seq) - 1}.{p}" for p in ("weight", "bias"))

    remapped = 0
    for k in cls_keys & csd.keys():
        v_src, v_tgt = csd[k], state_dict[k]
        if v_src.shape[1:] != v_tgt.shape[1:]:  # cls-conv input width differs across model scales; copy bias only
            continue
        v_tgt[valid] = v_src[idx[valid]].to(v_tgt.dtype)
        csd.pop(k)  # prevent intersect_dicts from copying these rows in the wrong (source) order
        remapped += 1
    if verbose and remapped:
        LOGGER.info(f"Remapped {n_match}/{tgt_nc} cls head rows from pretrained weights by class name")
    return remapped
```

  

### Method `ultralytics.nn.tasks.BaseModel.forward`[#](#ultralytics.nn.tasks.BaseModel.forward)

```
def forward(self, x, *args, **kwargs)
```

Perform forward pass of the model for either training or inference.

If x is a dict, calculates and returns the loss for training. Otherwise, returns predictions for inference.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `x` | `torch.Tensor | dict` | Input tensor for inference, or dict with image tensor and labels for training. | *required* |
| `*args` | `Any` | Variable length argument list. | *required* |
| `**kwargs` | `Any` | Arbitrary keyword arguments. | *required* |

**Returns**

| Type | Description |
| --- | --- |
| `Any` | Loss tuple from `loss()` if x is a dict (training), or network predictions from `predict()` (inference). |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L147-L163)

```
def forward(self, x, *args, **kwargs):
    """Perform forward pass of the model for either training or inference.

    If x is a dict, calculates and returns the loss for training. Otherwise, returns predictions for inference.

    Args:
        x (torch.Tensor | dict): Input tensor for inference, or dict with image tensor and labels for training.
        *args (Any): Variable length argument list.
        **kwargs (Any): Arbitrary keyword arguments.

    Returns:
        (Any): Loss tuple from `loss()` if x is a dict (training), or network predictions from `predict()`
            (inference).
    """
    if isinstance(x, dict):  # for cases of training and validating while training.
        return self.loss(x, *args, **kwargs)
    return self.predict(x, *args, **kwargs)
```

  

### Method `ultralytics.nn.tasks.BaseModel.fuse`[#](#ultralytics.nn.tasks.BaseModel.fuse)

```
def fuse(self, verbose=True, imgsz=640)
```

Fuse Conv/ConvTranspose and BatchNorm layers, and reparameterize RepConv/RepVGGDW for improved efficiency.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `verbose` | `bool` | Whether to print model information after fusion. | `True` |
| `imgsz` | `int | list` | Input image size used for FLOPs calculation. | `640` |

**Returns**

| Type | Description |
| --- | --- |
| `BaseModel` | The fused model. |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L244-L281)

```
def fuse(self, verbose=True, imgsz=640):
    """Fuse Conv/ConvTranspose and BatchNorm layers, and reparameterize RepConv/RepVGGDW for improved efficiency.

    Args:
        verbose (bool): Whether to print model information after fusion.
        imgsz (int | list): Input image size used for FLOPs calculation.

    Returns:
        (BaseModel): The fused model.
    """
    # BN folds into a QAT conv exactly, its per-channel weight range scales along; merged branches and transposed
    # convs have no such rescale for their ranges, so they stay as trained
    skip = (Conv2, ConvTranspose, RepConv, RepVGGDW) if is_qat(self) else ()
    if not self.is_fused():
        for m in self.model.modules():
            if isinstance(m, skip):
                continue
            if isinstance(m, (Conv, Conv2, DWConv)) and hasattr(m, "bn"):
                if isinstance(m, Conv2):
                    m.fuse_convs()
                m.conv = fuse_conv_and_bn(m.conv, m.bn)  # update conv
                delattr(m, "bn")  # remove batchnorm
                m.forward = m.forward_fuse  # update forward
            if isinstance(m, ConvTranspose) and hasattr(m, "bn"):
                m.conv_transpose = fuse_deconv_and_bn(m.conv_transpose, m.bn)
                delattr(m, "bn")  # remove batchnorm
                m.forward = m.forward_fuse  # update forward
            if isinstance(m, RepConv):
                m.fuse_convs()
                m.forward = m.forward_fuse  # update forward
            if isinstance(m, RepVGGDW):
                m.fuse()
                m.forward = m.forward_fuse
            if isinstance(m, Detect):
                m.fuse()  # remove the unused detection branch
        self.info(verbose=verbose, imgsz=imgsz)

    return self
```

  

### Method `ultralytics.nn.tasks.BaseModel.info`[#](#ultralytics.nn.tasks.BaseModel.info)

```
def info(self, detailed=False, verbose=True, imgsz=640)
```

Print model information.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `detailed` | `bool` | If True, prints out detailed information about the model. | `False` |
| `verbose` | `bool` | If True, prints out the model information. | `True` |
| `imgsz` | `int | list` | The size of the image used for computing model information. | `640` |

**Returns**

| Type | Description |
| --- | --- |
| `tuple | None` | Number of layers, parameters, gradients, and GFLOPs, or None if `verbose` is False. |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L292-L303)

```
def info(self, detailed=False, verbose=True, imgsz=640):
    """Print model information.

    Args:
        detailed (bool): If True, prints out detailed information about the model.
        verbose (bool): If True, prints out the model information.
        imgsz (int | list): The size of the image used for computing model information.

    Returns:
        (tuple | None): Number of layers, parameters, gradients, and GFLOPs, or None if `verbose` is False.
    """
    return model_info(self, detailed=detailed, verbose=verbose, imgsz=imgsz)
```

  

### Method `ultralytics.nn.tasks.BaseModel.init_criterion`[#](#ultralytics.nn.tasks.BaseModel.init_criterion)

```
def init_criterion(self)
```

Initialize the loss criterion for the BaseModel.

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L471-L473)

```
def init_criterion(self):
    """Initialize the loss criterion for the BaseModel."""
    raise NotImplementedError("compute_loss() needs to be implemented by task heads")
```

  

### Method `ultralytics.nn.tasks.BaseModel.is_fused`[#](#ultralytics.nn.tasks.BaseModel.is_fused)

```
def is_fused(self)
```

Return True once fuse() has nothing left to do.

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L283-L290)

```
def is_fused(self):
    """Return True once fuse() has nothing left to do."""
    return not any(
        (isinstance(m, (Conv, ConvTranspose)) and hasattr(m, "bn"))
        or (isinstance(m, (RepConv, RepVGGDW)) and hasattr(m, "conv1"))
        or (isinstance(m, Detect) and m.cv2 is not None and getattr(m, "one2one_cv2", None) is not None)
        for m in self.modules()
    )
```

  

### Method `ultralytics.nn.tasks.BaseModel.load`[#](#ultralytics.nn.tasks.BaseModel.load)

```
def load(self, weights, verbose=True)
```

Load weights into the model.

A first convolution whose input channel count differs from the source is filled from the source filters, summed for a single-channel model. When every tensor transfers, a YAML-built model with placeholder class names takes the source model's names.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `weights` | `dict | torch.nn.Module` | The pre-trained weights to be loaded. | *required* |
| `verbose` | `bool, optional` | Whether to log the transfer progress. | `True` |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L327-L381)

```
def load(self, weights, verbose=True):
    """Load weights into the model.

    A first convolution whose input channel count differs from the source is filled from the source filters, summed
    for a single-channel model. When every tensor transfers, a YAML-built model with placeholder class names takes
    the source model's names.

    Args:
        weights (dict | torch.nn.Module): The pre-trained weights to be loaded.
        verbose (bool, optional): Whether to log the transfer progress.
    """
    model = (weights.get("ema") or weights["model"]) if isinstance(weights, dict) else weights  # ema first
    csd = model.float().state_dict()  # checkpoint state_dict as FP32
    # Detect cls branch width (c3) depends on nc, so rebuild it at the source width to transfer its hidden layers,
    # but only when the head input widths match, since a branch from another model scale cannot run on this neck
    head, src_head = self.model[-1], getattr(model, "model", [None])[-1]
    if (
        isinstance(head, Detect)
        and isinstance(src_head, Detect)
        and not (self.is_fused() or model.is_fused())
        and [m[0].conv.in_channels for m in head.cv2] == [m[0].conv.in_channels for m in src_head.cv2]
    ):
        for attr in ("cv3", "one2one_cv3"):
            dst, src = getattr(head, attr, None), getattr(src_head, attr, None)
            if dst is not None and src is not None and dst[0][-1].in_channels != src[0][-1].in_channels:
                src = deepcopy(src)
                for s, d in zip(src, dst):
                    if s[-1].out_channels != d[-1].out_channels:  # new class count
                        s[-1] = nn.Conv2d(s[-1].in_channels, d[-1].out_channels, 1)
                    for sp, dp in zip(s.parameters(), d.parameters()):
                        sp.requires_grad_(dp.requires_grad)
                setattr(head, attr, src.to(dst[0][-1].weight.device, dst[0][-1].weight.dtype).train(dst.training))
                head.bias_init()

    # Remap classification head rows by class-name when nc differs (e.g. Obj365 -> COCO fine-tune)
    cls_remapped = self._remap_cls_by_names(csd, model, verbose=verbose)

    updated_csd = intersect_dicts(csd, self.state_dict())  # intersect
    self.load_state_dict(updated_csd, strict=False)  # load
    len_updated_csd = len(updated_csd) + cls_remapped
    first_conv = "model.0.conv.weight"  # hard-coded to yolo models, mostly used to boost multi-channel training
    w, src = self.state_dict().get(first_conv), csd.get(first_conv)
    if first_conv not in updated_csd and w is not None and src is not None and w.shape[2:] == src.shape[2:]:
        c1, c2 = min(len(w), len(src)), min(w.shape[1], src.shape[1])
        w[:c1, :c2] = src[:c1].sum(1, keepdim=True) if c2 == 1 else src[:c1, :c2]  # gray input sums RGB filters
        len_updated_csd += 1
    if len_updated_csd == len(self.state_dict()) and not hasattr(self, "set_classes"):  # World/YOLOE use embeddings
        names = getattr(model, "names", {})
        if getattr(self, "names", None) == {i: str(i) for i in range(len(names))}:  # YAML placeholder names
            self.names = dict(names)
    self.pt_path = getattr(model, "pt_path", None)  # provenance follows the weights selected above
    if verbose:
        LOGGER.info(f"Transferred {len_updated_csd}/{len(self.model.state_dict())} items from pretrained weights")
        if getattr(model, "is_fused", lambda: False)() and not self.is_fused():
            LOGGER.warning("Pretrained weights are fused for inference; train from the unfused checkpoint instead.")
```

  

### Method `ultralytics.nn.tasks.BaseModel.loss`[#](#ultralytics.nn.tasks.BaseModel.loss)

```
def loss(self, batch, preds=None)
```

Compute loss.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `batch` | `dict` | Batch to compute loss on. | *required* |
| `preds` | `torch.Tensor | list[torch.Tensor], optional` | Predictions. | `None` |

**Returns**

| Type | Description |
| --- | --- |
| `loss (torch.Tensor)` | Loss tensor for backpropagation. |
| `loss_items (dict[str, torch.Tensor])` | Detached loss components, as returned by the criterion. |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L453-L469)

```
def loss(self, batch, preds=None):
    """Compute loss.

    Args:
        batch (dict): Batch to compute loss on.
        preds (torch.Tensor | list[torch.Tensor], optional): Predictions.

    Returns:
        loss (torch.Tensor): Loss tensor for backpropagation.
        loss_items (dict[str, torch.Tensor]): Detached loss components, as returned by the criterion.
    """
    if getattr(self, "criterion", None) is None:
        self.criterion = self.init_criterion()

    if preds is None:
        preds = self.forward(batch["img"])
    return self.criterion(preds, batch)
```

  

### Method `ultralytics.nn.tasks.BaseModel.predict`[#](#ultralytics.nn.tasks.BaseModel.predict)

```
def predict(self, x, profile=False, augment=False, embed=None)
```

Perform a forward pass through the network.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `x` | `torch.Tensor` | The input tensor to the model. | *required* |
| `profile` | `bool` | Print the computation time of each layer if True. | `False` |
| `augment` | `bool` | Augment image during prediction. | `False` |
| `embed` | `list, optional` | A list of layer indices to return embeddings from. | `None` |

**Returns**

| Type | Description |
| --- | --- |
| `torch.Tensor | tuple[torch.Tensor, ...]` | The last output of the model, or per-image embedding vectors if `embed` is given. |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L165-L180)

```
def predict(self, x, profile=False, augment=False, embed=None):
    """Perform a forward pass through the network.

    Args:
        x (torch.Tensor): The input tensor to the model.
        profile (bool): Print the computation time of each layer if True.
        augment (bool): Augment image during prediction.
        embed (list, optional): A list of layer indices to return embeddings from.

    Returns:
        (torch.Tensor | tuple[torch.Tensor, ...]): The last output of the model, or per-image embedding vectors if
            `embed` is given.
    """
    if augment:
        return self._predict_augment(x)
    return self._predict_once(x, profile, embed)
```

---

  

## Class `ultralytics.nn.tasks.DetectionModel`[#](#ultralytics.nn.tasks.DetectionModel)

```
DetectionModel(cfg="yolo26n.yaml", ch=3, nc=None, verbose=True)
```

**Bases:** `BaseModel`

YOLO detection model.

This class implements the YOLO detection architecture, handling model initialization, forward pass, augmented inference, and loss computation for object detection tasks.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `cfg` | `str | dict` | Model configuration file path or dictionary. | `"yolo26n.yaml"` |
| `ch` | `int` | Number of input channels. | `3` |
| `nc` | `int, optional` | Number of classes. | `None` |
| `verbose` | `bool` | Whether to display model information. | `True` |

**Attributes**

| Name | Type | Description |
| --- | --- | --- |
| `yaml` | `dict` | Model configuration dictionary. |
| `model` | `torch.nn.Sequential` | The neural network model. |
| `save` | `list` | List of layer indices to save outputs from. |
| `names` | `dict` | Class names dictionary. |
| `inplace` | `bool` | Whether to use inplace operations. |
| `end2end` | `bool` | Whether the model uses end-to-end detection. |
| `stride` | `torch.Tensor` | Model stride values. |

**Methods**

| Name | Description |
| --- | --- |
| [`end2end`](#ultralytics.nn.tasks.DetectionModel.end2end) | Return whether the model uses end-to-end NMS-free detection. |
| [`_clip_augmented`](#ultralytics.nn.tasks.DetectionModel._clip_augmented) | Clip YOLO augmented inference tails. |
| [`_descale_pred`](#ultralytics.nn.tasks.DetectionModel._descale_pred) | De-scale predictions following augmented inference (inverse operation). |
| [`_predict_augment`](#ultralytics.nn.tasks.DetectionModel._predict_augment) | Perform augmentations on input image x and return augmented inference and train outputs. |
| [`end2end`](#ultralytics.nn.tasks.DetectionModel.end2end) | Select the inference head while retaining both branches for training. |
| [`init_criterion`](#ultralytics.nn.tasks.DetectionModel.init_criterion) | Initialize the loss criterion for the DetectionModel. |
| [`set_head_attr`](#ultralytics.nn.tasks.DetectionModel.set_head_attr) | Set attributes of the model head (last layer). |

**Examples**

Initialize a detection model

```
>>> model = DetectionModel("yolo26n.yaml", ch=3, nc=80)
>>> results = model.predict(image_tensor)
```

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L495-L653)

```
class DetectionModel(BaseModel):
    """YOLO detection model.

    This class implements the YOLO detection architecture, handling model initialization, forward pass, augmented
    inference, and loss computation for object detection tasks.

    Attributes:
        yaml (dict): Model configuration dictionary.
        model (torch.nn.Sequential): The neural network model.
        save (list): List of layer indices to save outputs from.
        names (dict): Class names dictionary.
        inplace (bool): Whether to use inplace operations.
        end2end (bool): Whether the model uses end-to-end detection.
        stride (torch.Tensor): Model stride values.

    Methods:
        __init__: Initialize the YOLO detection model.
        _predict_augment: Perform augmented inference.
        _descale_pred: De-scale predictions following augmented inference.
        _clip_augmented: Clip YOLO augmented inference tails.
        init_criterion: Initialize the loss criterion.

    Examples:
        Initialize a detection model
        >>> model = DetectionModel("yolo26n.yaml", ch=3, nc=80)
        >>> results = model.predict(image_tensor)
    """

    def __init__(self, cfg="yolo26n.yaml", ch=3, nc=None, verbose=True):
        """Initialize the YOLO detection model with the given config and parameters.

        Args:
            cfg (str | dict): Model configuration file path or dictionary.
            ch (int): Number of input channels.
            nc (int, optional): Number of classes.
            verbose (bool): Whether to display model information.
        """
        super().__init__()
        _initialize_yolo_model(self, cfg, ch, nc, verbose)

        # Build strides
        m = self.model[-1]  # Detect()
        if isinstance(m, Detect):  # includes all Detect subclasses like Segment, Pose, OBB, YOLOEDetect, YOLOESegment
            s = 256  # 2x min stride
            m.inplace = self.inplace

            def _forward(x):
                """Perform a forward pass through the model, handling different Detect subclass types accordingly."""
                output = self.forward(x)
                if "one2many" in output:
                    output = output["one2many"]
                return output["feats"]

            self.model.eval()  # Avoid changing batch statistics until training begins
            m.training = True  # Setting it to True to properly return strides
            m.stride = torch.tensor([s / x.shape[-2] for x in _forward(torch.zeros(1, ch, s, s))])  # forward
            self.stride = m.stride
            self.model.train()  # Set model back to training(default) mode
            m.bias_init()  # only run once
        else:
            self.stride = torch.Tensor([32])  # default stride, e.g., RTDETR

        # Init weights, biases
        initialize_weights(self)
        if verbose:
            self.info()
            LOGGER.info("")
```

  

### Property `ultralytics.nn.tasks.DetectionModel.end2end`[#](#ultralytics.nn.tasks.DetectionModel.end2end)

```
def end2end(self)
```

Return whether the model uses end-to-end NMS-free detection.

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L564-L566)

```
@property
def end2end(self):
    """Return whether the model uses end-to-end NMS-free detection."""
    return getattr(self.model[-1], "end2end", False)
```

  

### Method `ultralytics.nn.tasks.DetectionModel._clip_augmented`[#](#ultralytics.nn.tasks.DetectionModel._clip_augmented)

```
def _clip_augmented(self, y)
```

Clip YOLO augmented inference tails.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `y` | `list[torch.Tensor]` | List of detection tensors. | *required* |

**Returns**

| Type | Description |
| --- | --- |
| `list[torch.Tensor]` | Clipped detection tensors. |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L633-L649)

```
def _clip_augmented(self, y):
    """Clip YOLO augmented inference tails.

    Args:
        y (list[torch.Tensor]): List of detection tensors.

    Returns:
        (list[torch.Tensor]): Clipped detection tensors.
    """
    nl = self.model[-1].nl  # number of detection layers (P3-P5)
    g = sum(4**x for x in range(nl))  # grid points
    e = 1  # exclude layer count
    i = (y[0].shape[-1] // g) * sum(4**x for x in range(e))  # indices
    y[0] = y[0][..., :-i]  # large
    i = (y[-1].shape[-1] // g) * sum(4 ** (nl - 1 - x) for x in range(e))  # indices
    y[-1] = y[-1][..., i:]  # small
    return y
```

  

### Method `ultralytics.nn.tasks.DetectionModel._descale_pred`[#](#ultralytics.nn.tasks.DetectionModel._descale_pred)

```
def _descale_pred(p, flips, scale, img_size, dim=1)
```

De-scale predictions following augmented inference (inverse operation).

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `p` | `torch.Tensor` | Predictions tensor. | *required* |
| `flips` | `int | None` | Flip type (None=none, 2=ud, 3=lr). | *required* |
| `scale` | `float` | Scale factor. | *required* |
| `img_size` | `tuple` | Original image size (height, width). | *required* |
| `dim` | `int` | Dimension to split at. | `1` |

**Returns**

| Type | Description |
| --- | --- |
| `torch.Tensor` | De-scaled predictions. |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L612-L631)

```
@staticmethod
def _descale_pred(p, flips, scale, img_size, dim=1):
    """De-scale predictions following augmented inference (inverse operation).

    Args:
        p (torch.Tensor): Predictions tensor.
        flips (int | None): Flip type (None=none, 2=ud, 3=lr).
        scale (float): Scale factor.
        img_size (tuple): Original image size (height, width).
        dim (int): Dimension to split at.

    Returns:
        (torch.Tensor): De-scaled predictions.
    """
    p[:, :4] /= scale  # de-scale
    x, y, wh, cls = p.split((1, 1, 2, p.shape[dim] - 4), dim)
    if flips == 2:
        y = img_size[0] - y  # de-flip ud
    elif flips == 3:
        x = img_size[1] - x  # de-flip lr
    return torch.cat((x, y, wh, cls), dim)
```

  

### Method `ultralytics.nn.tasks.DetectionModel._predict_augment`[#](#ultralytics.nn.tasks.DetectionModel._predict_augment)

```
def _predict_augment(self, x)
```

Perform augmentations on input image x and return augmented inference and train outputs.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `x` | `torch.Tensor` | Input image tensor. | *required* |

**Returns**

| Type | Description |
| --- | --- |
| `tuple[torch.Tensor, None]` | Augmented inference output and None for train output. |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L587-L609)

```
def _predict_augment(self, x):
    """Perform augmentations on input image x and return augmented inference and train outputs.

    Args:
        x (torch.Tensor): Input image tensor.

    Returns:
        (tuple[torch.Tensor, None]): Augmented inference output and None for train output.
    """
    if getattr(self, "end2end", False) or type(self.model[-1]) is not Detect:
        LOGGER.warning("Model does not support 'augment=True', reverting to single-scale prediction.")
        return self._predict_once(x)
    img_size = x.shape[-2:]  # height, width
    s = [1, 0.83, 0.67]  # scales
    f = [None, 3, None]  # flips (2-ud, 3-lr)
    y = []  # outputs
    for si, fi in zip(s, f):
        xi = scale_img(x.flip(fi) if fi else x, si, gs=int(self.stride.max()))
        yi = super().predict(xi)[0]  # forward
        yi = self._descale_pred(yi, fi, si, img_size)
        y.append(yi)
    y = self._clip_augmented(y)  # clip augmented tails
    return torch.cat(y, -1), None  # augmented inference, train
```

  

### Method `ultralytics.nn.tasks.DetectionModel.end2end`[#](#ultralytics.nn.tasks.DetectionModel.end2end)

```
def end2end(self, value)
```

Select the inference head while retaining both branches for training.

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L569-L572)

```
@end2end.setter
def end2end(self, value):
    """Select the inference head while retaining both branches for training."""
    if isinstance(self.model[-1], Detect):
        self.model[-1].end2end = value
```

  

### Method `ultralytics.nn.tasks.DetectionModel.init_criterion`[#](#ultralytics.nn.tasks.DetectionModel.init_criterion)

```
def init_criterion(self)
```

Initialize the loss criterion for the DetectionModel.

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L651-L653)

```
def init_criterion(self):
    """Initialize the loss criterion for the DetectionModel."""
    return E2ELoss(self) if getattr(self.model[-1], "one2one_cv2", None) is not None else v8DetectionLoss(self)
```

  

### Method `ultralytics.nn.tasks.DetectionModel.set_head_attr`[#](#ultralytics.nn.tasks.DetectionModel.set_head_attr)

```
def set_head_attr(self, **kwargs)
```

Set attributes of the model head (last layer).

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `**kwargs` | `Any` | Arbitrary keyword arguments representing attributes to set. | *required* |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L574-L585)

```
def set_head_attr(self, **kwargs):
    """Set attributes of the model head (last layer).

    Args:
        **kwargs (Any): Arbitrary keyword arguments representing attributes to set.
    """
    head = self.model[-1]
    for k, v in kwargs.items():
        if not hasattr(head, k):
            LOGGER.warning(f"Head has no attribute '{k}'.")
            continue
        setattr(head, k, v)
```

---

  

## Class `ultralytics.nn.tasks.OBBModel`[#](#ultralytics.nn.tasks.OBBModel)

```
OBBModel(cfg="yolo26n-obb.yaml", ch=3, nc=None, verbose=True)
```

**Bases:** `DetectionModel`

YOLO Oriented Bounding Box (OBB) model.

This class extends DetectionModel to handle oriented bounding box detection tasks, providing specialized loss computation for rotated object detection.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `cfg` | `str | dict` | Model configuration file path or dictionary. | `"yolo26n-obb.yaml"` |
| `ch` | `int` | Number of input channels. | `3` |
| `nc` | `int, optional` | Number of classes. | `None` |
| `verbose` | `bool` | Whether to display model information. | `True` |

**Methods**

| Name | Description |
| --- | --- |
| [`init_criterion`](#ultralytics.nn.tasks.OBBModel.init_criterion) | Initialize the loss criterion for the model. |

**Examples**

Initialize an OBB model

```
>>> model = OBBModel("yolo26n-obb.yaml", ch=3, nc=80)
>>> results = model.predict(image_tensor)
```

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L656-L685)

```
class OBBModel(DetectionModel):
    """YOLO Oriented Bounding Box (OBB) model.

    This class extends DetectionModel to handle oriented bounding box detection tasks, providing specialized loss
    computation for rotated object detection.

    Methods:
        __init__: Initialize YOLO OBB model.
        init_criterion: Initialize the loss criterion for OBB detection.

    Examples:
        Initialize an OBB model
        >>> model = OBBModel("yolo26n-obb.yaml", ch=3, nc=80)
        >>> results = model.predict(image_tensor)
    """

    def __init__(self, cfg="yolo26n-obb.yaml", ch=3, nc=None, verbose=True):
        """Initialize YOLO OBB model with given config and parameters.

        Args:
            cfg (str | dict): Model configuration file path or dictionary.
            ch (int): Number of input channels.
            nc (int, optional): Number of classes.
            verbose (bool): Whether to display model information.
        """
        super().__init__(cfg=cfg, ch=ch, nc=nc, verbose=verbose)
```

  

### Method `ultralytics.nn.tasks.OBBModel.init_criterion`[#](#ultralytics.nn.tasks.OBBModel.init_criterion)

```
def init_criterion(self)
```

Initialize the loss criterion for the model.

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L683-L685)

```
def init_criterion(self):
    """Initialize the loss criterion for the model."""
    return E2ELoss(self, v8OBBLoss) if getattr(self.model[-1], "one2one_cv2", None) is not None else v8OBBLoss(self)
```

---

  

## Class `ultralytics.nn.tasks.SegmentationModel`[#](#ultralytics.nn.tasks.SegmentationModel)

```
SegmentationModel(cfg="yolo26n-seg.yaml", ch=3, nc=None, verbose=True)
```

**Bases:** `DetectionModel`

YOLO segmentation model.

This class extends DetectionModel to handle instance segmentation tasks, providing specialized loss computation for pixel-level object detection and segmentation.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `cfg` | `str | dict` | Model configuration file path or dictionary. | `"yolo26n-seg.yaml"` |
| `ch` | `int` | Number of input channels. | `3` |
| `nc` | `int, optional` | Number of classes. | `None` |
| `verbose` | `bool` | Whether to display model information. | `True` |

**Methods**

| Name | Description |
| --- | --- |
| [`init_criterion`](#ultralytics.nn.tasks.SegmentationModel.init_criterion) | Initialize the loss criterion for the SegmentationModel. |

**Examples**

Initialize a segmentation model

```
>>> model = SegmentationModel("yolo26n-seg.yaml", ch=3, nc=80)
>>> results = model.predict(image_tensor)
```

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L688-L718)

```
class SegmentationModel(DetectionModel):
    """YOLO segmentation model.

    This class extends DetectionModel to handle instance segmentation tasks, providing specialized loss computation for
    pixel-level object detection and segmentation.

    Methods:
        __init__: Initialize YOLO segmentation model.
        init_criterion: Initialize the loss criterion for segmentation.

    Examples:
        Initialize a segmentation model
        >>> model = SegmentationModel("yolo26n-seg.yaml", ch=3, nc=80)
        >>> results = model.predict(image_tensor)
    """

    def __init__(self, cfg="yolo26n-seg.yaml", ch=3, nc=None, verbose=True):
        """Initialize Ultralytics YOLO segmentation model with given config and parameters.

        Args:
            cfg (str | dict): Model configuration file path or dictionary.
            ch (int): Number of input channels.
            nc (int, optional): Number of classes.
            verbose (bool): Whether to display model information.
        """
        super().__init__(cfg=cfg, ch=ch, nc=nc, verbose=verbose)
```

  

### Method `ultralytics.nn.tasks.SegmentationModel.init_criterion`[#](#ultralytics.nn.tasks.SegmentationModel.init_criterion)

```
def init_criterion(self)
```

Initialize the loss criterion for the SegmentationModel.

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L715-L718)

```
def init_criterion(self):
    """Initialize the loss criterion for the SegmentationModel."""
    loss = SegmentLoss26 if isinstance(self.model[-1], Segment26) else v8SegmentationLoss
    return E2ELoss(self, loss) if getattr(self.model[-1], "one2one_cv2", None) is not None else loss(self)
```

---

  

## Class `ultralytics.nn.tasks.SemanticSegmentationModel`[#](#ultralytics.nn.tasks.SemanticSegmentationModel)

```
SemanticSegmentationModel(cfg="yolo26n-sem.yaml", ch=3, nc=None, verbose=True)
```

**Bases:** `BaseModel`

YOLO semantic segmentation model.

This class implements a semantic segmentation model that produces per-pixel class predictions. Unlike SegmentationModel (instance segmentation), this does not produce bounding boxes.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `cfg` | `str | dict` | Model configuration file path or dictionary. | `"yolo26n-sem.yaml"` |
| `ch` | `int` | Number of input channels. | `3` |
| `nc` | `int, optional` | Number of classes. | `None` |
| `verbose` | `bool` | Whether to display model information. | `True` |

**Methods**

| Name | Description |
| --- | --- |
| [`_apply`](#ultralytics.nn.tasks.SemanticSegmentationModel._apply) | Apply a function to all tensors in the model. |
| [`init_criterion`](#ultralytics.nn.tasks.SemanticSegmentationModel.init_criterion) | Initialize the loss criterion for semantic segmentation. |

**Examples**

Initialize a semantic segmentation model

```
>>> model = SemanticSegmentationModel("yolo26n-sem.yaml", ch=3, nc=19)
```

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L721-L790)

```
class SemanticSegmentationModel(BaseModel):
    """YOLO semantic segmentation model.

    This class implements a semantic segmentation model that produces per-pixel class predictions. Unlike
    SegmentationModel (instance segmentation), this does not produce bounding boxes.

    Methods:
        __init__: Initialize the semantic segmentation model.
        init_criterion: Initialize the loss criterion for semantic segmentation.

    Examples:
        Initialize a semantic segmentation model
        >>> model = SemanticSegmentationModel("yolo26n-sem.yaml", ch=3, nc=19)
    """

    def __init__(self, cfg="yolo26n-sem.yaml", ch=3, nc=None, verbose=True):
        """Initialize the YOLO semantic segmentation model.

        Args:
            cfg (str | dict): Model configuration file path or dictionary.
            ch (int): Number of input channels.
            nc (int, optional): Number of classes.
            verbose (bool): Whether to display model information.
        """
        super().__init__()
        _initialize_yolo_model(self, cfg, ch, nc, verbose)

        # Build strides: track smallest spatial size across all layers to find the deepest
        # backbone stride (e.g. P5/32). Head input alone is insufficient: the FPN upsamples
        # P5 away before the head, but the encoder still requires inputs aligned to that
        # deepest stride or FPN concats fail on rounding mismatches.
        m = self.model[-1]
        if isinstance(m, SemanticSegment):
            s = 256
            self.model.eval()
            m.training = True  # get training output (stride-4)
            min_h = [s]

            def _record(_m, _inp, out, _h=min_h):
                if isinstance(out, torch.Tensor) and out.ndim == 4:
                    _h[0] = min(_h[0], out.shape[-2])

            hooks = [layer.register_forward_hook(_record) for layer in self.model]
            try:
                self.forward(torch.zeros(1, ch, s, s))
            finally:
                for h in hooks:
                    h.remove()
            m.stride = torch.tensor([s / min_h[0]], dtype=torch.float32)  # e.g., 256/8 = 32
            self.stride = m.stride
            self.model.train()
        else:
            self.stride = torch.Tensor([32])

        initialize_weights(self)
        if verbose:
            self.info()
            LOGGER.info("")
```

  

### Method `ultralytics.nn.tasks.SemanticSegmentationModel._apply`[#](#ultralytics.nn.tasks.SemanticSegmentationModel._apply)

```
def _apply(self, fn)
```

Apply a function to all tensors in the model.

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L784-L790)

```
def _apply(self, fn):
    """Apply a function to all tensors in the model."""
    super()._apply(fn)
    m = self.model[-1]
    if isinstance(m, SemanticSegment):
        m.stride = fn(m.stride)
    return self
```

  

### Method `ultralytics.nn.tasks.SemanticSegmentationModel.init_criterion`[#](#ultralytics.nn.tasks.SemanticSegmentationModel.init_criterion)

```
def init_criterion(self)
```

Initialize the loss criterion for semantic segmentation.

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L780-L782)

```
def init_criterion(self):
    """Initialize the loss criterion for semantic segmentation."""
    return SemanticSegmentationLoss(self)
```

---

  

## Class `ultralytics.nn.tasks.PoseModel`[#](#ultralytics.nn.tasks.PoseModel)

```
PoseModel(cfg="yolo26n-pose.yaml", ch=3, nc=None, data_kpt_shape=(None, None), verbose=True)
```

**Bases:** `DetectionModel`

YOLO pose model.

This class extends DetectionModel to handle human pose estimation tasks, providing specialized loss computation for keypoint detection and pose estimation.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `cfg` | `str | dict` | Model configuration file path or dictionary. | `"yolo26n-pose.yaml"` |
| `ch` | `int` | Number of input channels. | `3` |
| `nc` | `int, optional` | Number of classes. | `None` |
| `data_kpt_shape` | `tuple` | Keypoint shape (num\_keypoints, num\_dims) that overrides the YAML `kpt_shape` if set. | `(None, None)` |
| `verbose` | `bool` | Whether to display model information. | `True` |

**Attributes**

| Name | Type | Description |
| --- | --- | --- |
| `kpt_shape` | `tuple` | Shape of keypoints data (num\_keypoints, num\_dimensions). |

**Methods**

| Name | Description |
| --- | --- |
| [`init_criterion`](#ultralytics.nn.tasks.PoseModel.init_criterion) | Initialize the loss criterion for the PoseModel. |

**Examples**

Initialize a pose model

```
>>> model = PoseModel("yolo26n-pose.yaml", ch=3, nc=1, data_kpt_shape=(17, 3))
>>> results = model.predict(image_tensor)
```

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L793-L833)

```
class PoseModel(DetectionModel):
    """YOLO pose model.

    This class extends DetectionModel to handle human pose estimation tasks, providing specialized loss computation for
    keypoint detection and pose estimation.

    Attributes:
        kpt_shape (tuple): Shape of keypoints data (num_keypoints, num_dimensions).

    Methods:
        __init__: Initialize YOLO pose model.
        init_criterion: Initialize the loss criterion for pose estimation.

    Examples:
        Initialize a pose model
        >>> model = PoseModel("yolo26n-pose.yaml", ch=3, nc=1, data_kpt_shape=(17, 3))
        >>> results = model.predict(image_tensor)
    """

    def __init__(self, cfg="yolo26n-pose.yaml", ch=3, nc=None, data_kpt_shape=(None, None), verbose=True):
        """Initialize Ultralytics YOLO Pose model.

        Args:
            cfg (str | dict): Model configuration file path or dictionary.
            ch (int): Number of input channels.
            nc (int, optional): Number of classes.
            data_kpt_shape (tuple): Keypoint shape (num_keypoints, num_dims) that overrides the YAML `kpt_shape` if set.
            verbose (bool): Whether to display model information.
        """
        if not isinstance(cfg, dict):
            cfg = yaml_model_load(cfg)  # load model YAML
        if any(data_kpt_shape) and list(data_kpt_shape) != list(cfg["kpt_shape"]):
            LOGGER.info(f"Overriding model.yaml kpt_shape={cfg['kpt_shape']} with kpt_shape={data_kpt_shape}")
            cfg["kpt_shape"] = data_kpt_shape
        super().__init__(cfg=cfg, ch=ch, nc=nc, verbose=verbose)
        self.kpt_shape = cfg["kpt_shape"]
```

  

### Method `ultralytics.nn.tasks.PoseModel.init_criterion`[#](#ultralytics.nn.tasks.PoseModel.init_criterion)

```
def init_criterion(self)
```

Initialize the loss criterion for the PoseModel.

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L830-L833)

```
def init_criterion(self):
    """Initialize the loss criterion for the PoseModel."""
    loss = PoseLoss26 if isinstance(self.model[-1], Pose26) else v8PoseLoss
    return E2ELoss(self, loss) if getattr(self.model[-1], "one2one_cv2", None) is not None else loss(self)
```

---

  

## Class `ultralytics.nn.tasks.DepthModel`[#](#ultralytics.nn.tasks.DepthModel)

```
DepthModel(cfg="yolo26n-depth.yaml", ch=3, nc=None, verbose=True)
```

**Bases:** `DetectionModel`

YOLO depth estimation model.

This class extends DetectionModel for monocular depth estimation, using YOLO backbone + FPN with a DPT-style dense depth decoder head. Follows the Depth Anything approach adapted to YOLO architecture.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `cfg` | `str | dict` | Model configuration file path or dictionary. | `"yolo26n-depth.yaml"` |
| `ch` | `int` | Number of input channels. | `3` |
| `nc` | `int, optional` | Number of classes. | `None` |
| `verbose` | `bool` | Whether to display model information. | `True` |

**Methods**

| Name | Description |
| --- | --- |
| [`init_criterion`](#ultralytics.nn.tasks.DepthModel.init_criterion) | Initialize the depth loss criterion. |

**Examples**

```
>>> model = DepthModel("yolo26n-depth.yaml", ch=3)
>>> results = model(image_tensor)
```

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L836-L860)

```
class DepthModel(DetectionModel):
    """YOLO depth estimation model.

    This class extends DetectionModel for monocular depth estimation, using YOLO backbone + FPN with a DPT-style dense
    depth decoder head. Follows the Depth Anything approach adapted to YOLO architecture.

    Examples:
        >>> model = DepthModel("yolo26n-depth.yaml", ch=3)
        >>> results = model(image_tensor)
    """

    def __init__(self, cfg="yolo26n-depth.yaml", ch=3, nc=None, verbose=True):
        """Initialize YOLO Depth model.

        Args:
            cfg (str | dict): Model configuration file path or dictionary.
            ch (int): Number of input channels.
            nc (int, optional): Number of classes.
            verbose (bool): Whether to display model information.
        """
        super().__init__(cfg=cfg, ch=ch, nc=nc, verbose=verbose)
```

  

### Method `ultralytics.nn.tasks.DepthModel.init_criterion`[#](#ultralytics.nn.tasks.DepthModel.init_criterion)

```
def init_criterion(self)
```

Initialize the depth loss criterion.

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L858-L860)

```
def init_criterion(self):
    """Initialize the depth loss criterion."""
    return DepthLoss26(self)
```

---

  

## Class `ultralytics.nn.tasks.ClassificationModel`[#](#ultralytics.nn.tasks.ClassificationModel)

```
ClassificationModel(cfg="yolo26n-cls.yaml", ch=3, nc=None, verbose=True)
```

**Bases:** `BaseModel`

YOLO classification model.

This class implements the YOLO classification architecture for image classification tasks, providing model initialization, configuration, and output reshaping capabilities.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `cfg` | `str | dict` | Model configuration file path or dictionary. | `"yolo26n-cls.yaml"` |
| `ch` | `int` | Number of input channels. | `3` |
| `nc` | `int, optional` | Number of classes. | `None` |
| `verbose` | `bool` | Whether to display model information. | `True` |

**Attributes**

| Name | Type | Description |
| --- | --- | --- |
| `yaml` | `dict` | Model configuration dictionary. |
| `model` | `torch.nn.Sequential` | The neural network model. |
| `stride` | `torch.Tensor` | Model stride values. |
| `names` | `dict` | Class names dictionary. |

**Methods**

| Name | Description |
| --- | --- |
| [`_from_yaml`](#ultralytics.nn.tasks.ClassificationModel._from_yaml) | Set Ultralytics YOLO model configurations and define the model architecture. |
| [`init_criterion`](#ultralytics.nn.tasks.ClassificationModel.init_criterion) | Initialize the loss criterion for the ClassificationModel. |
| [`reshape_outputs`](#ultralytics.nn.tasks.ClassificationModel.reshape_outputs) | Update a YOLO or TorchVision classification model to class count 'nc' if required. |

**Examples**

Initialize a classification model

```
>>> model = ClassificationModel("yolo26n-cls.yaml", ch=3, nc=1000)
>>> results = model.predict(image_tensor)
```

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L863-L952)

```
class ClassificationModel(BaseModel):
    """YOLO classification model.

    This class implements the YOLO classification architecture for image classification tasks, providing model
    initialization, configuration, and output reshaping capabilities.

    Attributes:
        yaml (dict): Model configuration dictionary.
        model (torch.nn.Sequential): The neural network model.
        stride (torch.Tensor): Model stride values.
        names (dict): Class names dictionary.

    Methods:
        __init__: Initialize ClassificationModel.
        _from_yaml: Set model configurations and define architecture.
        reshape_outputs: Update model to specified class count.
        init_criterion: Initialize the loss criterion.

    Examples:
        Initialize a classification model
        >>> model = ClassificationModel("yolo26n-cls.yaml", ch=3, nc=1000)
        >>> results = model.predict(image_tensor)
    """

    def __init__(self, cfg="yolo26n-cls.yaml", ch=3, nc=None, verbose=True):
        """Initialize ClassificationModel with YAML, channels, number of classes, verbose flag.

        Args:
            cfg (str | dict): Model configuration file path or dictionary.
            ch (int): Number of input channels.
            nc (int, optional): Number of classes.
            verbose (bool): Whether to display model information.
        """
        super().__init__()
        self._from_yaml(cfg, ch, nc, verbose)
```

  

### Method `ultralytics.nn.tasks.ClassificationModel._from_yaml`[#](#ultralytics.nn.tasks.ClassificationModel._from_yaml)

```
def _from_yaml(self, cfg, ch, nc, verbose)
```

Set Ultralytics YOLO model configurations and define the model architecture.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `cfg` | `str | dict` | Model configuration file path or dictionary. | *required* |
| `ch` | `int` | Number of input channels. | *required* |
| `nc` | `int, optional` | Number of classes. | *required* |
| `verbose` | `bool` | Whether to display model information. | *required* |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L899-L920)

```
def _from_yaml(self, cfg, ch, nc, verbose):
    """Set Ultralytics YOLO model configurations and define the model architecture.

    Args:
        cfg (str | dict): Model configuration file path or dictionary.
        ch (int): Number of input channels.
        nc (int, optional): Number of classes.
        verbose (bool): Whether to display model information.
    """
    self.yaml = cfg if isinstance(cfg, dict) else yaml_model_load(cfg)  # cfg dict

    # Define model
    ch = self.yaml["channels"] = self.yaml.get("channels", ch)  # input channels
    if nc and nc != self.yaml["nc"]:
        LOGGER.info(f"Overriding model.yaml nc={self.yaml['nc']} with nc={nc}")
        self.yaml["nc"] = nc  # override YAML value
    elif not nc and not self.yaml.get("nc", None):
        raise ValueError("nc not specified. Must specify nc in model.yaml or function arguments.")
    self.model, self.save = parse_model(deepcopy(self.yaml), ch=ch, verbose=verbose)  # model, savelist
    self.stride = torch.Tensor([1])  # no stride constraints
    self.names = {i: f"{i}" for i in range(self.yaml["nc"])}  # default names dict
    self.info()
```

  

### Method `ultralytics.nn.tasks.ClassificationModel.init_criterion`[#](#ultralytics.nn.tasks.ClassificationModel.init_criterion)

```
def init_criterion(self)
```

Initialize the loss criterion for the ClassificationModel.

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L950-L952)

```
def init_criterion(self):
    """Initialize the loss criterion for the ClassificationModel."""
    return v8ClassificationLoss()
```

  

### Method `ultralytics.nn.tasks.ClassificationModel.reshape_outputs`[#](#ultralytics.nn.tasks.ClassificationModel.reshape_outputs)

```
def reshape_outputs(model, nc)
```

Update a YOLO or TorchVision classification model to class count 'nc' if required.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `model` | `torch.nn.Module` | Model to update. | *required* |
| `nc` | `int` | New number of classes. | *required* |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L923-L948)

```
@staticmethod
def reshape_outputs(model, nc):
    """Update a YOLO or TorchVision classification model to class count 'nc' if required.

    Args:
        model (torch.nn.Module): Model to update.
        nc (int): New number of classes.
    """
    name, m = list((model.model if hasattr(model, "model") else model).named_children())[-1]  # last module
    if isinstance(m, Classify):  # YOLO Classify() head
        if m.linear.out_features != nc:
            m.linear = torch.nn.Linear(m.linear.in_features, nc)
    elif isinstance(m, torch.nn.Linear):  # ResNet, EfficientNet
        if m.out_features != nc:
            setattr(model, name, torch.nn.Linear(m.in_features, nc))
    elif isinstance(m, torch.nn.Sequential):
        types = [type(x) for x in m]
        if torch.nn.Linear in types:
            i = len(types) - 1 - types[::-1].index(torch.nn.Linear)  # last torch.nn.Linear index
            if m[i].out_features != nc:
                m[i] = torch.nn.Linear(m[i].in_features, nc)
        elif torch.nn.Conv2d in types:
            i = len(types) - 1 - types[::-1].index(torch.nn.Conv2d)  # last torch.nn.Conv2d index
            if m[i].out_channels != nc:
                m[i] = torch.nn.Conv2d(
                    m[i].in_channels, nc, m[i].kernel_size, m[i].stride, bias=m[i].bias is not None
                )
```

---

  

## Class `ultralytics.nn.tasks.RTDETRDetectionModel`[#](#ultralytics.nn.tasks.RTDETRDetectionModel)

```
RTDETRDetectionModel(cfg="rtdetr-l.yaml", ch=3, nc=None, verbose=True)
```

**Bases:** `DetectionModel`

RTDETR (Real-Time DEtection TRansformer) Detection Model class.

This class is responsible for constructing the RTDETR architecture, defining loss functions, and facilitating both the training and inference processes. RTDETR is a transformer-based object detection model that extends from the DetectionModel base class.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `cfg` | `str | dict` | Configuration file name or path. | `"rtdetr-l.yaml"` |
| `ch` | `int` | Number of input channels. | `3` |
| `nc` | `int, optional` | Number of classes. | `None` |
| `verbose` | `bool` | Print additional information during initialization. | `True` |

**Attributes**

| Name | Type | Description |
| --- | --- | --- |
| `nc` | `int` | Number of classes for detection. |
| `criterion` | `RTDETRDetectionLoss` | Loss function for training. |

**Methods**

| Name | Description |
| --- | --- |
| [`_remap_cls_by_names`](#ultralytics.nn.tasks.RTDETRDetectionModel._remap_cls_by_names) | Remap RT-DETR decoder cls-head rows by class name. |
| [`init_criterion`](#ultralytics.nn.tasks.RTDETRDetectionModel.init_criterion) | Initialize the loss criterion for the RTDETRDetectionModel. |
| [`loss`](#ultralytics.nn.tasks.RTDETRDetectionModel.loss) | Compute the loss for the given batch of data. |
| [`predict`](#ultralytics.nn.tasks.RTDETRDetectionModel.predict) | Perform a forward pass through the model. |

**Examples**

Initialize an RTDETR model

```
>>> model = RTDETRDetectionModel("rtdetr-l.yaml", ch=3, nc=80)
>>> results = model.predict(image_tensor)
```

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L955-L1122)

```
class RTDETRDetectionModel(DetectionModel):
    """RTDETR (Real-Time DEtection TRansformer) Detection Model class.

    This class is responsible for constructing the RTDETR architecture, defining loss functions, and facilitating both
    the training and inference processes. RTDETR is a transformer-based object detection model that extends from the
    DetectionModel base class.

    Attributes:
        nc (int): Number of classes for detection.
        criterion (RTDETRDetectionLoss): Loss function for training.

    Methods:
        __init__: Initialize the RTDETRDetectionModel.
        init_criterion: Initialize the loss criterion.
        loss: Compute loss for training.
        predict: Perform forward pass through the model.

    Examples:
        Initialize an RTDETR model
        >>> model = RTDETRDetectionModel("rtdetr-l.yaml", ch=3, nc=80)
        >>> results = model.predict(image_tensor)
    """

    def __init__(self, cfg="rtdetr-l.yaml", ch=3, nc=None, verbose=True):
        """Initialize the RTDETRDetectionModel.

        Args:
            cfg (str | dict): Configuration file name or path.
            ch (int): Number of input channels.
            nc (int, optional): Number of classes.
            verbose (bool): Print additional information during initialization.
        """
        super().__init__(cfg=cfg, ch=ch, nc=nc, verbose=verbose)
```

  

### Method `ultralytics.nn.tasks.RTDETRDetectionModel._remap_cls_by_names`[#](#ultralytics.nn.tasks.RTDETRDetectionModel._remap_cls_by_names)

```
def _remap_cls_by_names(self, csd: dict[str, torch.Tensor], src_model: torch.nn.Module, verbose: bool = True)
```

Remap RT-DETR decoder cls-head rows by class name.

Overrides BaseModel's YOLO-specific implementation: RT-DETR's classification tensors live under `score_head` and `class_embed` inside `RTDETRDecoder` rather than `Detect.cv3`. All of them are row-per-class, including the training-only `denoising_class_embed` embedding, so matched class rows transfer even when source and target `nc` differ; any residual shape mismatch is dropped by `intersect_dicts`.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `csd` | `dict` | Pretrained checkpoint state\_dict (will be mutated). | *required* |
| `src_model` | `torch.nn.Module` | Pretrained module, used to read `.names`. | *required* |
| `verbose` | `bool` | Log mapping summary. | `True` |

**Returns**

| Type | Description |
| --- | --- |
| `int` | Number of cls tensors remapped (counted toward "Transferred" log line). |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L989-L1037)

```
def _remap_cls_by_names(self, csd: dict[str, torch.Tensor], src_model: torch.nn.Module, verbose: bool = True):
    """Remap RT-DETR decoder cls-head rows by class name.

    Overrides BaseModel's YOLO-specific implementation: RT-DETR's classification tensors live under
    `score_head` and `class_embed` inside `RTDETRDecoder` rather than `Detect.cv3`. All of them are
    row-per-class, including the training-only `denoising_class_embed` embedding, so matched class rows
    transfer even when source and target `nc` differ; any residual shape mismatch is dropped by
    `intersect_dicts`.

    Args:
        csd (dict): Pretrained checkpoint state_dict (will be mutated).
        src_model (torch.nn.Module): Pretrained module, used to read `.names`.
        verbose (bool): Log mapping summary.

    Returns:
        (int): Number of cls tensors remapped (counted toward "Transferred" log line).
    """
    src_names = getattr(src_model, "names", None)
    tgt_names = getattr(self, "names", None)
    if not (isinstance(src_names, dict) and isinstance(tgt_names, dict)):
        return 0
    # Skip default placeholder names {0:"0", 1:"1", ...} (also catches empty dicts)
    if any(all(str(k) == str(v) for k, v in n.items()) for n in (src_names, tgt_names)):
        return 0

    src_lookup = {str(v).strip().lower(): k for k, v in src_names.items()}
    tgt_nc = len(tgt_names)
    idx = torch.tensor(
        [src_lookup.get(str(tgt_names[k]).strip().lower(), -1) for k in range(tgt_nc)], dtype=torch.long
    )
    n_match = int((idx >= 0).sum())
    # Skip if nothing matches, or class names already share order and count (intersect_dicts handles it directly)
    if n_match == 0 or (len(src_names) == tgt_nc and torch.equal(idx, torch.arange(tgt_nc))):
        return 0

    valid = idx >= 0
    state_dict = self.state_dict()
    cls_keys = {k for k in csd if ("score_head" in k or "class_embed" in k) and k in state_dict}
    remapped = 0
    for k in cls_keys:
        v_src, v_tgt = csd[k], state_dict[k]
        if v_src.ndim != v_tgt.ndim or v_src.shape[1:] != v_tgt.shape[1:]:
            continue
        v_tgt[valid] = v_src[idx[valid]].to(v_tgt.dtype)
        csd.pop(k)  # prevent intersect_dicts from copying these rows in the wrong (source) order
        remapped += 1
    if verbose and remapped:
        LOGGER.info(f"Remapped {n_match}/{tgt_nc} decoder cls head rows from pretrained weights by class name")
    return remapped
```

  

### Method `ultralytics.nn.tasks.RTDETRDetectionModel.init_criterion`[#](#ultralytics.nn.tasks.RTDETRDetectionModel.init_criterion)

```
def init_criterion(self)
```

Initialize the loss criterion for the RTDETRDetectionModel.

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L1039-L1043)

```
def init_criterion(self):
    """Initialize the loss criterion for the RTDETRDetectionModel."""
    from ultralytics.models.utils.loss import RTDETRDetectionLoss

    return RTDETRDetectionLoss(nc=self.nc, use_vfl=True)
```

  

### Method `ultralytics.nn.tasks.RTDETRDetectionModel.loss`[#](#ultralytics.nn.tasks.RTDETRDetectionModel.loss)

```
def loss(self, batch, preds=None)
```

Compute the loss for the given batch of data.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `batch` | `dict` | Dictionary containing image and label data. | *required* |
| `preds` | `tuple, optional` | Precomputed model predictions. | `None` |

**Returns**

| Type | Description |
| --- | --- |
| `loss (torch.Tensor)` | Total loss value. |
| `loss_items (dict)` | Main three detached losses in a dict. |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L1045-L1091)

```
def loss(self, batch, preds=None):
    """Compute the loss for the given batch of data.

    Args:
        batch (dict): Dictionary containing image and label data.
        preds (tuple, optional): Precomputed model predictions.

    Returns:
        loss (torch.Tensor): Total loss value.
        loss_items (dict): Main three detached losses in a dict.
    """
    if getattr(self, "criterion", None) is None:
        self.criterion = self.init_criterion()

    img = batch["img"]
    # NOTE: preprocess gt_bbox and gt_labels to list.
    bs = img.shape[0]
    batch_idx = batch["batch_idx"]
    gt_groups = [(batch_idx == i).sum().item() for i in range(bs)]
    targets = {
        "cls": batch["cls"].to(img.device, dtype=torch.long).view(-1),
        "bboxes": batch["bboxes"].to(device=img.device),
        "batch_idx": batch_idx.to(img.device, dtype=torch.long).view(-1),
        "gt_groups": gt_groups,
    }

    if preds is None:
        preds = self.predict(img, batch=targets)
    dec_bboxes, dec_scores, enc_bboxes, enc_scores, dn_meta = preds if self.training else preds[1]
    if dn_meta is None:
        dn_bboxes, dn_scores = None, None
    else:
        dn_bboxes, dec_bboxes = torch.split(dec_bboxes, dn_meta["dn_num_split"], dim=2)
        dn_scores, dec_scores = torch.split(dec_scores, dn_meta["dn_num_split"], dim=2)

    dec_bboxes = torch.cat([enc_bboxes.unsqueeze(0), dec_bboxes])  # (7, bs, 300, 4)
    dec_scores = torch.cat([enc_scores.unsqueeze(0), dec_scores])

    loss = self.criterion(
        (dec_bboxes, dec_scores), targets, dn_bboxes=dn_bboxes, dn_scores=dn_scores, dn_meta=dn_meta
    )
    # NOTE: There are like 12 losses in RTDETR, backward with all losses but only show the main three losses.
    return sum(loss.values()), {
        "giou_loss": loss["loss_giou"].detach(),
        "cls_loss": loss["loss_class"].detach(),
        "l1_loss": loss["loss_bbox"].detach(),
    }
```

  

### Method `ultralytics.nn.tasks.RTDETRDetectionModel.predict`[#](#ultralytics.nn.tasks.RTDETRDetectionModel.predict)

```
def predict(self, x, profile=False, batch=None, augment=False, embed=None)
```

Perform a forward pass through the model.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `x` | `torch.Tensor` | The input tensor. | *required* |
| `profile` | `bool` | If True, profile the computation time for each layer. | `False` |
| `batch` | `dict, optional` | Ground truth targets passed to the decoder head for denoising during training. | `None` |
| `augment` | `bool` | Unused, accepted for API compatibility. | `False` |
| `embed` | `list, optional` | A list of layer indices to return embeddings from. | `None` |

**Returns**

| Type | Description |
| --- | --- |
| `torch.Tensor | tuple` | Decoder head output, or per-image embedding vectors if `embed` is given. |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L1093-L1122)

```
def predict(self, x, profile=False, batch=None, augment=False, embed=None):
    """Perform a forward pass through the model.

    Args:
        x (torch.Tensor): The input tensor.
        profile (bool): If True, profile the computation time for each layer.
        batch (dict, optional): Ground truth targets passed to the decoder head for denoising during training.
        augment (bool): Unused, accepted for API compatibility.
        embed (list, optional): A list of layer indices to return embeddings from.

    Returns:
        (torch.Tensor | tuple): Decoder head output, or per-image embedding vectors if `embed` is given.
    """
    y, dt, embeddings = [], [], []  # outputs
    embed = frozenset(embed) if embed else {-1}
    max_idx = max(embed)
    for m in self.model[:-1]:  # except the head part
        if m.f != -1:  # if not from previous layer
            x = y[m.f] if isinstance(m.f, int) else [x if j == -1 else y[j] for j in m.f]  # from earlier layers
        if profile:
            self._profile_one_layer(m, x, dt)
        x = m(x)  # run
        y.append(x if m.i in self.save else None)  # save output
        if m.i in embed:
            embeddings.append(torch.nn.functional.adaptive_avg_pool2d(x, (1, 1)).squeeze(-1).squeeze(-1))  # flatten
            if m.i == max_idx:
                return torch.unbind(torch.cat(embeddings, 1), dim=0)
    head = self.model[-1]
    x = head([y[j] for j in head.f], batch)  # head inference
    return x
```

---

  

## Class `ultralytics.nn.tasks.WorldModel`[#](#ultralytics.nn.tasks.WorldModel)

```
WorldModel(cfg="yolov8s-world.yaml", ch=3, nc=None, verbose=True)
```

**Bases:** `DetectionModel`

YOLOv8 World Model.

This class implements the YOLOv8 World model for open-vocabulary object detection, supporting text-based class specification and CLIP model integration for zero-shot detection capabilities.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `cfg` | `str | dict` | Model configuration file path or dictionary. | `"yolov8s-world.yaml"` |
| `ch` | `int` | Number of input channels. | `3` |
| `nc` | `int, optional` | Number of classes. | `None` |
| `verbose` | `bool` | Whether to display model information. | `True` |

**Attributes**

| Name | Type | Description |
| --- | --- | --- |
| `txt_feats` | `torch.Tensor` | Text feature embeddings for classes. |
| `clip_model` | `torch.nn.Module` | CLIP model for text encoding. |

**Methods**

| Name | Description |
| --- | --- |
| [`get_text_pe`](#ultralytics.nn.tasks.WorldModel.get_text_pe) | Get text prompt embeddings using the CLIP model. |
| [`loss`](#ultralytics.nn.tasks.WorldModel.loss) | Compute loss. |
| [`predict`](#ultralytics.nn.tasks.WorldModel.predict) | Perform a forward pass through the model. |
| [`set_classes`](#ultralytics.nn.tasks.WorldModel.set_classes) | Set classes in advance so that model could do offline-inference without clip model. |

**Examples**

Initialize a world model

```
>>> model = WorldModel("yolov8s-world.yaml", ch=3, nc=80)
>>> model.set_classes(["person", "car", "bicycle"])
>>> results = model.predict(image_tensor)
```

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L1125-L1253)

```
class WorldModel(DetectionModel):
    """YOLOv8 World Model.

    This class implements the YOLOv8 World model for open-vocabulary object detection, supporting text-based class
    specification and CLIP model integration for zero-shot detection capabilities.

    Attributes:
        txt_feats (torch.Tensor): Text feature embeddings for classes.
        clip_model (torch.nn.Module): CLIP model for text encoding.

    Methods:
        __init__: Initialize YOLOv8 world model.
        set_classes: Set classes for offline inference.
        get_text_pe: Get text prompt embeddings.
        predict: Perform forward pass with text features.
        loss: Compute loss with text features.

    Examples:
        Initialize a world model
        >>> model = WorldModel("yolov8s-world.yaml", ch=3, nc=80)
        >>> model.set_classes(["person", "car", "bicycle"])
        >>> results = model.predict(image_tensor)
    """

    def __init__(self, cfg="yolov8s-world.yaml", ch=3, nc=None, verbose=True):
        """Initialize YOLOv8 world model with given config and parameters.

        Args:
            cfg (str | dict): Model configuration file path or dictionary.
            ch (int): Number of input channels.
            nc (int, optional): Number of classes.
            verbose (bool): Whether to display model information.
        """
        self.txt_feats = torch.randn(1, nc or 80, 512)  # features placeholder
        self.clip_model = None  # CLIP model placeholder
        super().__init__(cfg=cfg, ch=ch, nc=nc, verbose=verbose)
```

  

### Method `ultralytics.nn.tasks.WorldModel.get_text_pe`[#](#ultralytics.nn.tasks.WorldModel.get_text_pe)

```
def get_text_pe(self, text, batch=80, cache_clip_model=False)
```

Get text prompt embeddings using the CLIP model.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `text` | `list[str]` | List of class names. | *required* |
| `batch` | `int` | Batch size for processing text tokens. | `80` |
| `cache_clip_model` | `bool` | Whether to cache the CLIP model. | `False` |

**Returns**

| Type | Description |
| --- | --- |
| `torch.Tensor` | Text prompt embeddings. |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L1173-L1194)

```
def get_text_pe(self, text, batch=80, cache_clip_model=False):
    """Get text prompt embeddings using the CLIP model.

    Args:
        text (list[str]): List of class names.
        batch (int): Batch size for processing text tokens.
        cache_clip_model (bool): Whether to cache the CLIP model.

    Returns:
        (torch.Tensor): Text prompt embeddings.
    """
    from ultralytics.nn.text_model import build_text_model

    device = next(self.model.parameters()).device
    if not getattr(self, "clip_model", None) and cache_clip_model:
        # For backwards compatibility of models lacking clip_model attribute
        self.clip_model = build_text_model("clip:ViT-B/32", device=device)
    model = self.clip_model if cache_clip_model else build_text_model("clip:ViT-B/32", device=device)
    text_token = model.tokenize(text)
    txt_feats = [model.encode_text(token).detach() for token in text_token.split(batch)]
    txt_feats = txt_feats[0] if len(txt_feats) == 1 else torch.cat(txt_feats, dim=0)
    return txt_feats.reshape(-1, len(text), txt_feats.shape[-1])
```

  

### Method `ultralytics.nn.tasks.WorldModel.loss`[#](#ultralytics.nn.tasks.WorldModel.loss)

```
def loss(self, batch, preds=None)
```

Compute loss.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `batch` | `dict` | Batch to compute loss on. | *required* |
| `preds` | `torch.Tensor | list[torch.Tensor], optional` | Predictions. | `None` |

**Returns**

| Type | Description |
| --- | --- |
| `loss (torch.Tensor)` | Loss tensor for backpropagation. |
| `loss_items (dict[str, torch.Tensor])` | Detached loss components, as returned by the criterion. |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L1237-L1253)

```
def loss(self, batch, preds=None):
    """Compute loss.

    Args:
        batch (dict): Batch to compute loss on.
        preds (torch.Tensor | list[torch.Tensor], optional): Predictions.

    Returns:
        loss (torch.Tensor): Loss tensor for backpropagation.
        loss_items (dict[str, torch.Tensor]): Detached loss components, as returned by the criterion.
    """
    if getattr(self, "criterion", None) is None:
        self.criterion = self.init_criterion()

    if preds is None:
        preds = self.forward(batch["img"], txt_feats=batch["txt_feats"])
    return self.criterion(preds, batch)
```

  

### Method `ultralytics.nn.tasks.WorldModel.predict`[#](#ultralytics.nn.tasks.WorldModel.predict)

```
def predict(self, x, profile=False, txt_feats=None, augment=False, embed=None)
```

Perform a forward pass through the model.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `x` | `torch.Tensor` | The input tensor. | *required* |
| `profile` | `bool` | If True, profile the computation time for each layer. | `False` |
| `txt_feats` | `torch.Tensor, optional` | Text features to use instead of the cached `self.txt_feats`. | `None` |
| `augment` | `bool` | Unused, accepted for API compatibility. | `False` |
| `embed` | `list, optional` | A list of layer indices to return embeddings from. | `None` |

**Returns**

| Type | Description |
| --- | --- |
| `torch.Tensor | tuple` | Model output, or per-image embedding vectors if `embed` is given. |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L1196-L1235)

```
def predict(self, x, profile=False, txt_feats=None, augment=False, embed=None):
    """Perform a forward pass through the model.

    Args:
        x (torch.Tensor): The input tensor.
        profile (bool): If True, profile the computation time for each layer.
        txt_feats (torch.Tensor, optional): Text features to use instead of the cached `self.txt_feats`.
        augment (bool): Unused, accepted for API compatibility.
        embed (list, optional): A list of layer indices to return embeddings from.

    Returns:
        (torch.Tensor | tuple): Model output, or per-image embedding vectors if `embed` is given.
    """
    txt_feats = (self.txt_feats if txt_feats is None else txt_feats).type_as(x)
    if txt_feats.shape[0] != x.shape[0] or self.model[-1].export:
        txt_feats = txt_feats.expand(x.shape[0], -1, -1)
    ori_txt_feats = txt_feats.clone()
    y, dt, embeddings = [], [], []  # outputs
    embed = frozenset(embed) if embed else {-1}
    max_idx = max(embed)
    for m in self.model:
        if m.f != -1:  # if not from previous layer
            x = y[m.f] if isinstance(m.f, int) else [x if j == -1 else y[j] for j in m.f]  # from earlier layers
        if profile:
            self._profile_one_layer(m, x, dt)
        if isinstance(m, C2fAttn):
            x = m(x, txt_feats)
        elif isinstance(m, WorldDetect):
            x = m(x, ori_txt_feats)
        elif isinstance(m, ImagePoolingAttn):
            txt_feats = m(x, txt_feats)
        else:
            x = m(x)  # run

        y.append(x if m.i in self.save else None)  # save output
        if m.i in embed:
            embeddings.append(torch.nn.functional.adaptive_avg_pool2d(x, (1, 1)).squeeze(-1).squeeze(-1))  # flatten
            if m.i == max_idx:
                return torch.unbind(torch.cat(embeddings, 1), dim=0)
    return x
```

  

### Method `ultralytics.nn.tasks.WorldModel.set_classes`[#](#ultralytics.nn.tasks.WorldModel.set_classes)

```
def set_classes(self, text, batch=80, cache_clip_model=False)
```

Set classes in advance so that model could do offline-inference without clip model.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `text` | `list[str]` | List of class names. | *required* |
| `batch` | `int` | Batch size for processing text tokens. | `80` |
| `cache_clip_model` | `bool` | Whether to cache the CLIP model. | `False` |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L1162-L1171)

```
def set_classes(self, text, batch=80, cache_clip_model=False):
    """Set classes in advance so that model could do offline-inference without clip model.

    Args:
        text (list[str]): List of class names.
        batch (int): Batch size for processing text tokens.
        cache_clip_model (bool): Whether to cache the CLIP model.
    """
    self.txt_feats = self.get_text_pe(text, batch=batch, cache_clip_model=cache_clip_model)
    self.model[-1].nc = len(text)
```

---

  

## Class `ultralytics.nn.tasks.YOLOEModel`[#](#ultralytics.nn.tasks.YOLOEModel)

```
YOLOEModel(cfg="yoloe-v8s.yaml", ch=3, nc=None, verbose=True)
```

**Bases:** `DetectionModel`

YOLOE detection model.

This class implements the YOLOE architecture for efficient object detection with text and visual prompts, supporting both prompt-based and prompt-free inference modes.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `cfg` | `str | dict` | Model configuration file path or dictionary. | `"yoloe-v8s.yaml"` |
| `ch` | `int` | Number of input channels. | `3` |
| `nc` | `int, optional` | Number of classes. | `None` |
| `verbose` | `bool` | Whether to display model information. | `True` |

**Attributes**

| Name | Type | Description |
| --- | --- | --- |
| `pe` | `torch.Tensor` | Prompt embeddings for classes. |
| `clip_model` | `torch.nn.Module` | CLIP model for text encoding. |

**Methods**

| Name | Description |
| --- | --- |
| [`get_cls_pe`](#ultralytics.nn.tasks.YOLOEModel.get_cls_pe) | Get class prompt embeddings. |
| [`get_text_pe`](#ultralytics.nn.tasks.YOLOEModel.get_text_pe) | Get text prompt embeddings using the CLIP model. |
| [`get_visual_pe`](#ultralytics.nn.tasks.YOLOEModel.get_visual_pe) | Get visual prompt embeddings. |
| [`get_vocab`](#ultralytics.nn.tasks.YOLOEModel.get_vocab) | Get fused vocabulary layer from the model. |
| [`loss`](#ultralytics.nn.tasks.YOLOEModel.loss) | Compute loss. |
| [`predict`](#ultralytics.nn.tasks.YOLOEModel.predict) | Perform a forward pass through the model. |
| [`set_classes`](#ultralytics.nn.tasks.YOLOEModel.set_classes) | Set classes in advance so that model could do offline-inference without clip model. |
| [`set_vocab`](#ultralytics.nn.tasks.YOLOEModel.set_vocab) | Set vocabulary for the prompt-free model. |

**Examples**

Initialize a YOLOE model

```
>>> model = YOLOEModel("yoloe-v8s.yaml", ch=3, nc=80)
>>> results = model.predict(image_tensor, tpe=text_embeddings)
```

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L1256-L1529)

```
class YOLOEModel(DetectionModel):
    """YOLOE detection model.

    This class implements the YOLOE architecture for efficient object detection with text and visual prompts, supporting
    both prompt-based and prompt-free inference modes.

    Attributes:
        pe (torch.Tensor): Prompt embeddings for classes.
        clip_model (torch.nn.Module): CLIP model for text encoding.

    Methods:
        __init__: Initialize YOLOE model.
        get_text_pe: Get text prompt embeddings.
        get_visual_pe: Get visual embeddings.
        set_vocab: Set vocabulary for prompt-free model.
        get_vocab: Get fused vocabulary layer.
        set_classes: Set classes for offline inference.
        get_cls_pe: Get class prompt embeddings.
        predict: Perform forward pass with prompts.
        loss: Compute loss with prompts.

    Examples:
        Initialize a YOLOE model
        >>> model = YOLOEModel("yoloe-v8s.yaml", ch=3, nc=80)
        >>> results = model.predict(image_tensor, tpe=text_embeddings)
    """

    def __init__(self, cfg="yoloe-v8s.yaml", ch=3, nc=None, verbose=True):
        """Initialize YOLOE model with given config and parameters.

        Args:
            cfg (str | dict): Model configuration file path or dictionary.
            ch (int): Number of input channels.
            nc (int, optional): Number of classes.
            verbose (bool): Whether to display model information.
        """
        super().__init__(cfg=cfg, ch=ch, nc=nc, verbose=verbose)
        self.text_model = self.yaml.get("text_model", "mobileclip:blt")
```

  

### Method `ultralytics.nn.tasks.YOLOEModel.get_cls_pe`[#](#ultralytics.nn.tasks.YOLOEModel.get_cls_pe)

```
def get_cls_pe(self, tpe, vpe)
```

Get class prompt embeddings.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `tpe` | `torch.Tensor | None` | Text prompt embeddings. | *required* |
| `vpe` | `torch.Tensor | None` | Visual prompt embeddings. | *required* |

**Returns**

| Type | Description |
| --- | --- |
| `torch.Tensor` | Class prompt embeddings. |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L1434-L1453)

```
def get_cls_pe(self, tpe, vpe):
    """Get class prompt embeddings.

    Args:
        tpe (torch.Tensor | None): Text prompt embeddings.
        vpe (torch.Tensor | None): Visual prompt embeddings.

    Returns:
        (torch.Tensor): Class prompt embeddings.
    """
    all_pe = []
    if tpe is not None:
        assert tpe.ndim == 3
        all_pe.append(tpe)
    if vpe is not None:
        assert vpe.ndim == 3
        all_pe.append(vpe)
    if not all_pe:
        all_pe.append(getattr(self, "pe", torch.zeros(1, 80, 512)))
    return torch.cat(all_pe, dim=1)
```

  

### Method `ultralytics.nn.tasks.YOLOEModel.get_text_pe`[#](#ultralytics.nn.tasks.YOLOEModel.get_text_pe)

```
def get_text_pe(self, text, batch=80, cache_clip_model=False, without_reprta=False)
```

Get text prompt embeddings using the CLIP model.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `text` | `list[str]` | List of class names. | *required* |
| `batch` | `int` | Batch size for processing text tokens. | `80` |
| `cache_clip_model` | `bool` | Whether to cache the CLIP model. | `False` |
| `without_reprta` | `bool` | Whether to return text embeddings without reprta module processing. | `False` |

**Returns**

| Type | Description |
| --- | --- |
| `torch.Tensor` | Text prompt embeddings in the model's parameter dtype. |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L1296-L1331)

```
@smart_inference_mode()
def get_text_pe(self, text, batch=80, cache_clip_model=False, without_reprta=False):
    """Get text prompt embeddings using the CLIP model.

    Args:
        text (list[str]): List of class names.
        batch (int): Batch size for processing text tokens.
        cache_clip_model (bool): Whether to cache the CLIP model.
        without_reprta (bool): Whether to return text embeddings without reprta module processing.

    Returns:
        (torch.Tensor): Text prompt embeddings in the model's parameter dtype.
    """
    from ultralytics.nn.text_model import build_text_model

    assert len(text), f"Expected at least one class name, but got {text}"
    param = next(self.model.parameters())
    device = param.device
    if not getattr(self, "clip_model", None) and cache_clip_model:
        # For backwards compatibility of models lacking clip_model attribute
        self.clip_model = build_text_model(getattr(self, "text_model", "mobileclip:blt"), device=device)

    model = (
        self.clip_model
        if cache_clip_model
        else build_text_model(getattr(self, "text_model", "mobileclip:blt"), device=device)
    )
    text_token = model.tokenize(text)
    txt_feats = [model.encode_text(token).detach() for token in text_token.split(batch)]
    txt_feats = txt_feats[0] if len(txt_feats) == 1 else torch.cat(txt_feats, dim=0)
    txt_feats = txt_feats.reshape(-1, len(text), txt_feats.shape[-1]).to(param.dtype)  # CLIP always emits float32
    if without_reprta:
        return txt_feats

    head = self.model[-1]
    assert isinstance(head, YOLOEDetect)
    return head.get_tpe(txt_feats)  # run auxiliary text head
```

  

### Method `ultralytics.nn.tasks.YOLOEModel.get_visual_pe`[#](#ultralytics.nn.tasks.YOLOEModel.get_visual_pe)

```
def get_visual_pe(self, img, visual)
```

Get visual prompt embeddings.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `img` | `torch.Tensor` | Input image tensor. | *required* |
| `visual` | `torch.Tensor` | Visual prompts, either (B, N, H, W) prompt masks or (B, N, D) embeddings. | *required* |

**Returns**

| Type | Description |
| --- | --- |
| `torch.Tensor` | Visual prompt embeddings. |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L1334-L1344)

```
@smart_inference_mode()
def get_visual_pe(self, img, visual):
    """Get visual prompt embeddings.

    Args:
        img (torch.Tensor): Input image tensor.
        visual (torch.Tensor): Visual prompts, either (B, N, H, W) prompt masks or (B, N, D) embeddings.

    Returns:
        (torch.Tensor): Visual prompt embeddings.
    """
    return self(img, vpe=visual, return_vpe=True)
```

  

### Method `ultralytics.nn.tasks.YOLOEModel.get_vocab`[#](#ultralytics.nn.tasks.YOLOEModel.get_vocab)

```
def get_vocab(self, names)
```

Get fused vocabulary layer from the model.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `names` | `list[str]` | List of class names. | *required* |

**Returns**

| Type | Description |
| --- | --- |
| `nn.ModuleList` | List of vocabulary modules. |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L1387-L1412)

```
def get_vocab(self, names):
    """Get fused vocabulary layer from the model.

    Args:
        names (list[str]): List of class names.

    Returns:
        (nn.ModuleList): List of vocabulary modules.
    """
    assert not self.training
    head = self.model[-1]
    assert isinstance(head, YOLOEDetect)
    assert not head.is_fused
    names = list(check_class_names(names).values())  # validate before fusing the head, which cannot be undone

    tpe = self.get_text_pe(names)
    self.set_classes(names, tpe)
    device = next(self.model.parameters()).device
    head.fuse(self.pe.to(device))  # fuse prompt embeddings to classify head

    cv3 = head.one2one_cv3 if head.end2end else head.cv3
    vocab = nn.ModuleList()
    for cls_head in cv3:
        assert isinstance(cls_head, nn.Sequential)
        vocab.append(cls_head[-1])
    return vocab
```

  

### Method `ultralytics.nn.tasks.YOLOEModel.loss`[#](#ultralytics.nn.tasks.YOLOEModel.loss)

```
def loss(self, batch, preds=None)
```

Compute loss.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `batch` | `dict` | Batch to compute loss on. | *required* |
| `preds` | `torch.Tensor | list[torch.Tensor], optional` | Predictions. | `None` |

**Returns**

| Type | Description |
| --- | --- |
| `loss (torch.Tensor)` | Loss tensor for backpropagation. |
| `loss_items (dict[str, torch.Tensor])` | Detached loss components, as returned by the criterion. |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L1499-L1529)

```
def loss(self, batch, preds=None):
    """Compute loss.

    Args:
        batch (dict): Batch to compute loss on.
        preds (torch.Tensor | list[torch.Tensor], optional): Predictions.

    Returns:
        loss (torch.Tensor): Loss tensor for backpropagation.
        loss_items (dict[str, torch.Tensor]): Detached loss components, as returned by the criterion.
    """
    if getattr(self, "criterion", None) is None:
        from ultralytics.utils.loss import TVPDetectLoss

        visual_prompt = batch.get("visuals", None) is not None  # TODO
        self.criterion = (
            (
                E2ELoss(self, TVPDetectLoss)
                if getattr(self.model[-1], "one2one_cv2", None) is not None
                else TVPDetectLoss(self)
            )
            if visual_prompt
            else self.init_criterion()
        )
    if preds is None:
        preds = self.forward(
            batch["img"],
            tpe=None if "visuals" in batch else batch.get("txt_feats", None),
            vpe=batch.get("visuals", None),
        )
    return self.criterion(preds, batch)
```

  

### Method `ultralytics.nn.tasks.YOLOEModel.predict`[#](#ultralytics.nn.tasks.YOLOEModel.predict)

```
def predict(self, x, profile=False, tpe=None, augment=False, embed=None, vpe=None, return_vpe=False)
```

Perform a forward pass through the model.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `x` | `torch.Tensor` | The input tensor. | *required* |
| `profile` | `bool` | If True, profile the computation time for each layer. | `False` |
| `tpe` | `torch.Tensor, optional` | Text prompt embeddings. | `None` |
| `augment` | `bool` | Unused, accepted for API compatibility. | `False` |
| `embed` | `list, optional` | A list of layer indices to return embeddings from. | `None` |
| `vpe` | `torch.Tensor, optional` | Visual prompt embeddings. | `None` |
| `return_vpe` | `bool` | If True, return visual prompt embeddings. | `False` |

**Returns**

| Type | Description |
| --- | --- |
| `torch.Tensor | tuple` | Model output, visual prompt embeddings if `return_vpe`, or per-image embedding vectors if `embed` is given. |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L1455-L1497)

```
def predict(self, x, profile=False, tpe=None, augment=False, embed=None, vpe=None, return_vpe=False):
    """Perform a forward pass through the model.

    Args:
        x (torch.Tensor): The input tensor.
        profile (bool): If True, profile the computation time for each layer.
        tpe (torch.Tensor, optional): Text prompt embeddings.
        augment (bool): Unused, accepted for API compatibility.
        embed (list, optional): A list of layer indices to return embeddings from.
        vpe (torch.Tensor, optional): Visual prompt embeddings.
        return_vpe (bool): If True, return visual prompt embeddings.

    Returns:
        (torch.Tensor | tuple): Model output, visual prompt embeddings if `return_vpe`, or per-image embedding
            vectors if `embed` is given.
    """
    y, dt, embeddings = [], [], []  # outputs
    b = x.shape[0]
    embed = frozenset(embed) if embed else {-1}
    max_idx = max(embed)
    for m in self.model:
        if m.f != -1:  # if not from previous layer
            x = y[m.f] if isinstance(m.f, int) else [x if j == -1 else y[j] for j in m.f]  # from earlier layers
        if profile:
            self._profile_one_layer(m, x, dt)
        if isinstance(m, YOLOEDetect):
            vpe = m.get_vpe(x, vpe) if vpe is not None else None
            if return_vpe:
                assert vpe is not None
                assert not self.training
                return vpe
            cls_pe = self.get_cls_pe(m.get_tpe(tpe), vpe).type_as(x[0])
            if cls_pe.shape[0] != b or m.export:
                cls_pe = cls_pe.expand(b, -1, -1)
            x.append(cls_pe)  # adding cls embedding
        x = m(x)  # run

        y.append(x if m.i in self.save else None)  # save output
        if m.i in embed:
            embeddings.append(torch.nn.functional.adaptive_avg_pool2d(x, (1, 1)).squeeze(-1).squeeze(-1))  # flatten
            if m.i == max_idx:
                return torch.unbind(torch.cat(embeddings, 1), dim=0)
    return x
```

  

### Method `ultralytics.nn.tasks.YOLOEModel.set_classes`[#](#ultralytics.nn.tasks.YOLOEModel.set_classes)

```
def set_classes(self, names, embeddings)
```

Set classes in advance so that model could do offline-inference without clip model.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `names` | `list[str]` | List of class names. | *required* |
| `embeddings` | `torch.Tensor` | Embeddings tensor. | *required* |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L1414-L1432)

```
def set_classes(self, names, embeddings):
    """Set classes in advance so that model could do offline-inference without clip model.

    Args:
        names (list[str]): List of class names.
        embeddings (torch.Tensor): Embeddings tensor.
    """
    assert not hasattr(self.model[-1], "lrpc"), (
        "Prompt-free model does not support setting classes. Please try with Text/Visual prompt models."
    )
    assert embeddings.ndim == 3
    names = check_class_names(names)  # validate before any state is written
    if self.model[-1].is_fused:  # validators drop "/" synonyms
        assert {i: n.split("/", 1)[0] for i, n in names.items()} == {
            i: n.split("/", 1)[0] for i, n in self.names.items()
        }, "Class embeddings are fused; use an unfused YOLOE model to change classes."
    self.names = names
    self.pe = embeddings
    self.model[-1].nc = len(names)
```

  

### Method `ultralytics.nn.tasks.YOLOEModel.set_vocab`[#](#ultralytics.nn.tasks.YOLOEModel.set_vocab)

```
def set_vocab(self, vocab, names, one2one_vocab=None)
```

Set vocabulary for the prompt-free model.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `vocab` | `nn.ModuleList` | One-to-many vocabulary items returned by `get_vocab` for `names`. | *required* |
| `names` | `list[str]` | List of class names. | *required* |
| `one2one_vocab` | `nn.ModuleList | None` | One-to-one vocabulary items. When provided, both the one-to-many and one-to-one prompt-free heads are built, so the `nms` argument keeps selecting between them at inference. When omitted, only the branch selected by `end2end` is built, as before. | `None` |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L1346-L1385)

```
def set_vocab(self, vocab, names, one2one_vocab=None):
    """Set vocabulary for the prompt-free model.

    Args:
        vocab (nn.ModuleList): One-to-many vocabulary items returned by ``get_vocab`` for ``names``.
        names (list[str]): List of class names.
        one2one_vocab (nn.ModuleList | None): One-to-one vocabulary items. When provided, both the one-to-many and
            one-to-one prompt-free heads are built, so the ``nms`` argument keeps selecting between them at
            inference. When omitted, only the branch selected by ``end2end`` is built, as before.
    """
    assert not self.training
    head = self.model[-1]
    assert isinstance(head, YOLOEDetect)
    names = check_class_names(names)  # validate before the re-parameterization below, which cannot be undone
    # Cache anchors for head
    with torch.no_grad():  # a tracked warmup would build a graph through the backbone
        self(next(self.parameters()).new_empty(1, 3, self.args["imgsz"], self.args["imgsz"]))  # warmup

    # re-parameterization for prompt-free model, one LRPC head per (vocabulary, loc branch, cls branch)
    if one2one_vocab is None:  # single vocabulary for the branch end2end selects
        e2e = "one2one_" if head.end2end else ""
        branches = {"lrpc": (vocab, getattr(head, f"{e2e}cv2"), getattr(head, f"{e2e}cv3"))}
    else:
        branches = {
            "lrpc": (vocab, head.cv2, head.cv3),
            "one2one_lrpc": (one2one_vocab, head.one2one_cv2, head.one2one_cv3),
        }
    assert all(len(v) == head.nl for v, _, _ in branches.values()), f"Each vocabulary needs {head.nl} items."
    for name, (v, cv2, cv3) in branches.items():
        lrpc = (LRPCHead(cls, pf[-1], loc[-1], enabled=i != 2) for i, (cls, pf, loc) in enumerate(zip(v, cv3, cv2)))
        setattr(head, name, nn.ModuleList(lrpc))
        for loc_head, cls_head in zip(cv2, cv3):
            assert isinstance(loc_head, nn.Sequential)
            assert isinstance(cls_head, nn.Sequential)
            del loc_head[-1]
            del cls_head[-1]
    if one2one_vocab is None:
        head.fuse()  # LRPC is built for one branch; discard the other before inference can select it.
    self.model[-1].nc = len(names)
    self.names = names
```

---

  

## Class `ultralytics.nn.tasks.YOLOESegModel`[#](#ultralytics.nn.tasks.YOLOESegModel)

```
YOLOESegModel(cfg="yoloe-v8s-seg.yaml", ch=3, nc=None, verbose=True)
```

**Bases:** `YOLOEModel`, `SegmentationModel`

YOLOE segmentation model.

This class extends YOLOEModel to handle instance segmentation tasks with text and visual prompts, providing specialized loss computation for pixel-level object detection and segmentation.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `cfg` | `str | dict` | Model configuration file path or dictionary. | `"yoloe-v8s-seg.yaml"` |
| `ch` | `int` | Number of input channels. | `3` |
| `nc` | `int, optional` | Number of classes. | `None` |
| `verbose` | `bool` | Whether to display model information. | `True` |

**Methods**

| Name | Description |
| --- | --- |
| [`loss`](#ultralytics.nn.tasks.YOLOESegModel.loss) | Compute loss. |

**Examples**

Initialize a YOLOE segmentation model

```
>>> model = YOLOESegModel("yoloe-v8s-seg.yaml", ch=3, nc=80)
>>> results = model.predict(image_tensor, tpe=text_embeddings)
```

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L1532-L1584)

```
class YOLOESegModel(YOLOEModel, SegmentationModel):
    """YOLOE segmentation model.

    This class extends YOLOEModel to handle instance segmentation tasks with text and visual prompts, providing
    specialized loss computation for pixel-level object detection and segmentation.

    Methods:
        __init__: Initialize YOLOE segmentation model.
        loss: Compute loss with prompts for segmentation.

    Examples:
        Initialize a YOLOE segmentation model
        >>> model = YOLOESegModel("yoloe-v8s-seg.yaml", ch=3, nc=80)
        >>> results = model.predict(image_tensor, tpe=text_embeddings)
    """

    def __init__(self, cfg="yoloe-v8s-seg.yaml", ch=3, nc=None, verbose=True):
        """Initialize YOLOE segmentation model with given config and parameters.

        Args:
            cfg (str | dict): Model configuration file path or dictionary.
            ch (int): Number of input channels.
            nc (int, optional): Number of classes.
            verbose (bool): Whether to display model information.
        """
        super().__init__(cfg=cfg, ch=ch, nc=nc, verbose=verbose)
```

  

### Method `ultralytics.nn.tasks.YOLOESegModel.loss`[#](#ultralytics.nn.tasks.YOLOESegModel.loss)

```
def loss(self, batch, preds=None)
```

Compute loss.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `batch` | `dict` | Batch to compute loss on. | *required* |
| `preds` | `torch.Tensor | list[torch.Tensor], optional` | Predictions. | `None` |

**Returns**

| Type | Description |
| --- | --- |
| `loss (torch.Tensor)` | Loss tensor for backpropagation. |
| `loss_items (dict[str, torch.Tensor])` | Detached loss components, as returned by the criterion. |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L1559-L1584)

```
def loss(self, batch, preds=None):
    """Compute loss.

    Args:
        batch (dict): Batch to compute loss on.
        preds (torch.Tensor | list[torch.Tensor], optional): Predictions.

    Returns:
        loss (torch.Tensor): Loss tensor for backpropagation.
        loss_items (dict[str, torch.Tensor]): Detached loss components, as returned by the criterion.
    """
    if getattr(self, "criterion", None) is None:
        from ultralytics.utils.loss import TVPSegmentLoss

        visual_prompt = batch.get("visuals", None) is not None  # TODO
        self.criterion = (
            (
                E2ELoss(self, TVPSegmentLoss)
                if getattr(self.model[-1], "one2one_cv2", None) is not None
                else TVPSegmentLoss(self)
            )
            if visual_prompt
            else self.init_criterion()
        )

    return super().loss(batch, preds)
```

---

  

## Class `ultralytics.nn.tasks.Ensemble`[#](#ultralytics.nn.tasks.Ensemble)

```
Ensemble()
```

**Bases:** `torch.nn.ModuleList`

Ensemble of models.

This class allows combining multiple YOLO models into an ensemble for improved performance through model averaging or other ensemble techniques.

**Methods**

| Name | Description |
| --- | --- |
| [`forward`](#ultralytics.nn.tasks.Ensemble.forward) | Run ensemble forward pass and concatenate predictions from all models. |

**Examples**

Create an ensemble of models

```
>>> ensemble = Ensemble()
>>> ensemble.append(model1)
>>> ensemble.append(model2)
>>> results = ensemble(image_tensor)
```

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L1587-L1625)

```
class Ensemble(torch.nn.ModuleList):
    """Ensemble of models.

    This class allows combining multiple YOLO models into an ensemble for improved performance through model averaging
    or other ensemble techniques.

    Methods:
        __init__: Initialize an ensemble of models.
        forward: Generate predictions from all models in the ensemble.

    Examples:
        Create an ensemble of models
        >>> ensemble = Ensemble()
        >>> ensemble.append(model1)
        >>> ensemble.append(model2)
        >>> results = ensemble(image_tensor)
    """

    def __init__(self):
        """Initialize an ensemble of models."""
        super().__init__()
```

  

### Method `ultralytics.nn.tasks.Ensemble.forward`[#](#ultralytics.nn.tasks.Ensemble.forward)

```
def forward(self, x, augment=False, profile=False)
```

Run ensemble forward pass and concatenate predictions from all models.

**Args**

| Name | Type | Description | Default |
| --- | --- | --- | --- |
| `x` | `torch.Tensor` | Input tensor. | *required* |
| `augment` | `bool` | Whether to augment the input. | `False` |
| `profile` | `bool` | Whether to profile the model. | `False` |

**Returns**

| Type | Description |
| --- | --- |
| `y (torch.Tensor)` | Predictions from all models concatenated along the anchor dimension. |
| `train_out (None)` | Always None for ensemble inference. |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L1609-L1625)

```
def forward(self, x, augment=False, profile=False):
    """Run ensemble forward pass and concatenate predictions from all models.

    Args:
        x (torch.Tensor): Input tensor.
        augment (bool): Whether to augment the input.
        profile (bool): Whether to profile the model.

    Returns:
        y (torch.Tensor): Predictions from all models concatenated along the anchor dimension.
        train_out (None): Always None for ensemble inference.
    """
    y = [module(x, augment=augment, profile=profile)[0] for module in self]
    # y = torch.stack(y).max(0)[0]  # max ensemble
    # y = torch.stack(y).mean(0)  # mean ensemble
    y = torch.cat(y, 2)  # nms ensemble, y shape(B, C, HW*num_models)
    return y, None  # inference, train output
```

---

  

## Class `ultralytics.nn.tasks._SafeLoad`[#](#ultralytics.nn.tasks._SafeLoad)

```
_SafeLoad()
```

Opt-in restricted checkpoint loading that reconstructs only known model classes and builds models without eval.

Loading uses `weights_only=True` plus an allow-list of known classes. Enabled per-process by the `ULTRALYTICS_SAFE_LOAD` env flag, or per-call by `torch_safe_load(..., safe_only=True)`. Default loading (flag off) is unchanged. The globals a restricted load registers stay registered for the process, so they also apply to any other `torch.load(weights_only=True)` call made afterwards.

**Methods**

| Name | Description |
| --- | --- |
| [`_build`](#ultralytics.nn.tasks._SafeLoad._build) | Build the known data globals and legacy aliases; model classes are resolved only when referenced. |
| [`activation`](#ultralytics.nn.tasks._SafeLoad.activation) | Resolve a model-yaml `activation` spec to a `torch.nn` module instance without `eval()`. |
| [`loading`](#ultralytics.nn.tasks._SafeLoad.loading) | Prepare a `weights_only=True` load by registering the globals a checkpoint needs and marking the thread. |
| [`restricted`](#ultralytics.nn.tasks._SafeLoad.restricted) | Return whether model construction should use the no-eval, known-layer path (env flag or in-progress load). |

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L1696-L1870)

```
class _SafeLoad:
    """Opt-in restricted checkpoint loading that reconstructs only known model classes and builds models without eval.

    Loading uses `weights_only=True` plus an allow-list of known classes. Enabled per-process by the
    `ULTRALYTICS_SAFE_LOAD` env flag, or per-call by `torch_safe_load(..., safe_only=True)`. Default loading (flag off)
    is unchanged. The globals a restricted load registers stay registered for the process, so they also apply to any
    other `torch.load(weights_only=True)` call made afterwards.
    """

    # Restricted loading needs torch 2.6+: the checkpoint global scan and `(obj, "module.Name")` allow-list aliases.
    # On older torch restricted loading degrades to a standard load.
    SUPPORTED = hasattr(torch.serialization, "get_unsafe_globals_in_checkpoint")
    _registry = None  # {"module.Name": allow-list entry}, built once per process
    _lock = (
        threading.Lock()
    )  # add_safe_globals rebinds a process-global set; held across _build(), so no load may run at import
    _local = threading.local()  # per-thread flag set while a weights_only load is in progress
```

  

### Method `ultralytics.nn.tasks._SafeLoad._build`[#](#ultralytics.nn.tasks._SafeLoad._build)

```
def _build(cls)
```

Build the known data globals and legacy aliases; model classes are resolved only when referenced.

[GitHubultralytics/nn/tasks.py](https://github.com/ultralytics/ultralytics/blob/main/ultralytics/nn/tasks.py#L1831-L1870)

```
@classmethod
def _build(cls):
    """Build the known data globals and legacy aliases; model classes are resolved only when referenced."""
    import enum
    import pathlib

    import ultralytics.utils.loss as ul_loss

    allow = []

    # Non-nn.Module data globals in official checkpoints, incl. the pre-8.0.44 `ultralytics.yolo.utils` path.
    scalar = np.float64(0).__reduce__()[0]
    allow += [np.dtype, (scalar, "numpy.core.multiarray.scalar"), (scalar, "numpy._core.multiarray.scalar")]
    allow.append(IterableSimpleNamespace)
    allow.append((IterableSimpleNamespace, "ultralytics.yolo.utils.IterableSimpleNamespace"))

    # Legacy/cross-platform aliases (pickled paths with no current class namespace), mirroring temporary_modules().
    def _getattr(obj, name):  # ckpts pickle `Detect.forward` and `InterpolationMode.BILINEAR` via getattr
        if isinstance(obj, type) and not name.startswith("__") and issubclass(obj, (nn.Module, enum.Enum)):
            return getattr(obj, name)
        if isinstance(obj, nn.Module) and name 

<a id="installed-api-introspected"></a>

## Installed Package API & Signatures (Introspected)

**Note:** Package `ultralytics` is an optional dependency or feature not loaded in this environment.

<a id="introspect-ultralytics"></a>
### `ultralytics`

*(Symbol not currently imported or optional dependency)*

<a id="introspect-ultralytics-yolo"></a>
### `ultralytics.YOLO`

*(Symbol not currently imported or optional dependency)*
