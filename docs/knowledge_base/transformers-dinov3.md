# transformers-dinov3 — local API reference


<a id="ps-huggingface-co-docs-transformers-main-en-model-doc-dinov2"></a>

## Source: https://huggingface.co/docs/transformers/main/en/model_doc/dinov2

Transformers documentation

DINOv2

# Transformers

 🏡 View all docsAWS Trainium & InferentiaAccelerateArgillaAutoTrainBitsandbytesCLIChat UIDataset viewerDatasetsDeploying on AWSDiffusersDistilabelEvaluateGoogle CloudGoogle TPUsGradioHubHub Python LibraryHuggingface.jsInference Endpoints (dedicated)Inference ProvidersKernelsLeRobotLeaderboardsLightevalMicrosoft AzureOpenEnvOptimumPEFTReachy MiniSafetensorsSentence TransformersTRLTasksText Embeddings InferenceText Generation InferenceTokenizersTrackioTransformersTransformers.jsXetsmolagentstimm

Search documentation

mainv5.21.0v5.20.2v5.19.0v5.17.0v5.15.1v5.14.0v5.13.1v5.12.0v5.11.0v5.10.4v5.9.0v5.8.1v5.7.0v5.6.2v5.5.4v5.4.0v5.3.0v5.2.0v5.1.0v5.0.0v4.57.6v4.56.2v4.55.4v4.53.3v4.52.3v4.51.3v4.50.0v4.49.0v4.48.2v4.47.1v4.46.3v4.45.2v4.44.2v4.43.4v4.42.4v4.41.2v4.40.2v4.39.3v4.38.2v4.37.2v4.36.1v4.35.2v4.34.1v4.33.3v4.32.1v4.31.0v4.30.0v4.29.1v4.28.1v4.27.2v4.26.1v4.25.1v4.24.0v4.23.1v4.22.2v4.21.3v4.20.1v4.19.4v4.18.0v4.17.0v4.16.2v4.15.0v4.14.1v4.13.0v4.12.5v4.11.3v4.10.1v4.9.2v4.8.2v4.7.0v4.6.0v4.5.1v4.4.2v4.3.3v4.2.2v4.1.1v4.0.1v3.5.1v3.4.0v3.3.1v3.2.0v3.1.0v3.0.2v2.11.0v2.10.0v2.9.1v2.8.0v2.7.0v2.6.0v2.5.1v2.4.1v2.3.0v2.2.2v2.1.1v2.0.0v1.2.0v1.1.0v1.0.0doc-builder-html ARDEENESFRHIITJAKOPTROTETRZH

 

Get started

[Transformers](/docs/transformers/main/en/index)[Installation](/docs/transformers/main/en/installation)[Quickstart](/docs/transformers/main/en/quicktour)

Base classes

Models

Preprocessors

Inference

Pipeline API

Generate API

Optimization

Chat with models

Serving

Training

Get started

Customization

[Parameter-efficient fine-tuning](/docs/transformers/main/en/peft)

Performance

Distributed training

Hardware

Quantization

Ecosystem integrations

Resources

API

Main classes

Models

Text models

Vision models

[Aimv2](/docs/transformers/main/en/model_doc/aimv2)[BEiT](/docs/transformers/main/en/model_doc/beit)[BiT](/docs/transformers/main/en/model_doc/bit)[CHMv2](/docs/transformers/main/en/model_doc/chmv2)[Conditional DETR](/docs/transformers/main/en/model_doc/conditional_detr)[ConvNeXT](/docs/transformers/main/en/model_doc/convnext)[ConvNeXTV2](/docs/transformers/main/en/model_doc/convnextv2)[CvT](/docs/transformers/main/en/model_doc/cvt)[D-FINE](/docs/transformers/main/en/model_doc/d_fine)[DAB-DETR](/docs/transformers/main/en/model_doc/dab-detr)[Deformable DETR](/docs/transformers/main/en/model_doc/deformable_detr)[DEIMv2](/docs/transformers/main/en/model_doc/deimv2)[DeiT](/docs/transformers/main/en/model_doc/deit)[Depth Anything](/docs/transformers/main/en/model_doc/depth_anything)[Depth Anything V2](/docs/transformers/main/en/model_doc/depth_anything_v2)[DepthPro](/docs/transformers/main/en/model_doc/depth_pro)[DETR](/docs/transformers/main/en/model_doc/detr)[DiNAT](/docs/transformers/main/en/model_doc/dinat)[DINOV2](/docs/transformers/main/en/model_doc/dinov2)[DINOv2 with Registers](/docs/transformers/main/en/model_doc/dinov2_with_registers)[DINOv3](/docs/transformers/main/en/model_doc/dinov3)[DPT](/docs/transformers/main/en/model_doc/dpt)[EfficientLoFTR](/docs/transformers/main/en/model_doc/efficientloftr)[EfficientNet](/docs/transformers/main/en/model_doc/efficientnet)[EoMT](/docs/transformers/main/en/model_doc/eomt)[EoMT-DINOv3](/docs/transformers/main/en/model_doc/eomt_dinov3)[FocalNet](/docs/transformers/main/en/model_doc/focalnet)[GLPN](/docs/transformers/main/en/model_doc/glpn)[HGNet-V2](/docs/transformers/main/en/model_doc/hgnet_v2)[Hiera](/docs/transformers/main/en/model_doc/hiera)[I-JEPA](/docs/transformers/main/en/model_doc/ijepa)[ImageGPT](/docs/transformers/main/en/model_doc/imagegpt)[LeViT](/docs/transformers/main/en/model_doc/levit)[LightGlue](/docs/transformers/main/en/model_doc/lightglue)[LW-DETR](/docs/transformers/main/en/model_doc/lw_detr)[Mask2Former](/docs/transformers/main/en/model_doc/mask2former)[MaskFormer](/docs/transformers/main/en/model_doc/maskformer)[MLCD](/docs/transformers/main/en/model_doc/mlcd)[MobileNetV1](/docs/transformers/main/en/model_doc/mobilenet_v1)[MobileNetV2](/docs/transformers/main/en/model_doc/mobilenet_v2)[MobileViT](/docs/transformers/main/en/model_doc/mobilevit)[MobileViTV2](/docs/transformers/main/en/model_doc/mobilevitv2)[Pixio](/docs/transformers/main/en/model_doc/pixio)[PoolFormer](/docs/transformers/main/en/model_doc/poolformer)[Prompt Depth Anything](/docs/transformers/main/en/model_doc/prompt_depth_anything)[Pyramid Vision Transformer (PVT)](/docs/transformers/main/en/model_doc/pvt)[Pyramid Vision Transformer v2 (PVTv2)](/docs/transformers/main/en/model_doc/pvt_v2)[RADIO](/docs/transformers/main/en/model_doc/radio)[RegNet](/docs/transformers/main/en/model_doc/regnet)[ResNet](/docs/transformers/main/en/model_doc/resnet)[RF-DETR](/docs/transformers/main/en/model_doc/rf_detr)[RT-DETR](/docs/transformers/main/en/model_doc/rt_detr)[RT-DETRv2](/docs/transformers/main/en/model_doc/rt_detr_v2)[SAM2](/docs/transformers/main/en/model_doc/sam2)[Sam3Tracker](/docs/transformers/main/en/model_doc/sam3_tracker)[Sapiens2](/docs/transformers/main/en/model_doc/sapiens2)[SegFormer](/docs/transformers/main/en/model_doc/segformer)[SegGpt](/docs/transformers/main/en/model_doc/seggpt)[Segment Anything](/docs/transformers/main/en/model_doc/sam)[Segment Anything High Quality](/docs/transformers/main/en/model_doc/sam_hq)[SuperGlue](/docs/transformers/main/en/model_doc/superglue)[SuperPoint](/docs/transformers/main/en/model_doc/superpoint)[SwiftFormer](/docs/transformers/main/en/model_doc/swiftformer)[Swin Transformer](/docs/transformers/main/en/model_doc/swin)[Swin Transformer V2](/docs/transformers/main/en/model_doc/swinv2)[Swin2SR](/docs/transformers/main/en/model_doc/swin2sr)[Table Transformer](/docs/transformers/main/en/model_doc/table-transformer)[TextNet](/docs/transformers/main/en/model_doc/textnet)[Timm Wrapper](/docs/transformers/main/en/model_doc/timm_wrapper)[UperNet](/docs/transformers/main/en/model_doc/upernet)[UVDoc](/docs/transformers/main/en/model_doc/uvdoc)[VidEoMT](/docs/transformers/main/en/model_doc/videomt)[Vision Transformer (ViT)](/docs/transformers/main/en/model_doc/vit)[ViTDet](/docs/transformers/main/en/model_doc/vitdet)[ViTMAE](/docs/transformers/main/en/model_doc/vit_mae)[ViTMatte](/docs/transformers/main/en/model_doc/vitmatte)[ViTMSN](/docs/transformers/main/en/model_doc/vit_msn)[ViTPose](/docs/transformers/main/en/model_doc/vitpose)[YOLOS](/docs/transformers/main/en/model_doc/yolos)[ZoeDepth](/docs/transformers/main/en/model_doc/zoedepth)

Audio models

Video models

Multimodal models

Reinforcement learning models

Time series models

Internal helpers

Reference

You are viewing main version, which requires [installation from source](/docs/transformers/installation#install-from-source). If you'd like
regular pip install, checkout the latest stable version ([v5.21.0](/docs/transformers/v5.21.0/model_doc/dinov2)).

![Hugging Face's logo](/front/assets/huggingface_logo-noborder.svg)

Join the Hugging Face community

and get access to the augmented documentation experience

Collaborate on models, datasets and Spaces

Faster examples with accelerated inference

Switch between documentation themes

[Sign Up](/join)

to get started

*This model was published in HF papers on 2023-04-14 and contributed to Hugging Face Transformers on 2023-07-18.*

Copy page

![FlashAttention](https://img.shields.io/badge/%E2%9A%A1%EF%B8%8E%20FlashAttention-eae0c8?style=flat) ![SDPA](https://img.shields.io/badge/SDPA-DE3412?style=flat&logo=pytorch&logoColor=white)

# DINOv2

[DINOv2](https://huggingface.co/papers/2304.07193) is a vision foundation model that uses [ViT](./vit) as a feature extractor for multiple downstream tasks like image classification and depth estimation. It focuses on stabilizing and accelerating training through techniques like a faster memory-efficient attention, sequence packing, improved stochastic depth, Fully Sharded Data Parallel (FSDP), and model distillation.

You can find all the original DINOv2 checkpoints under the [Dinov2](https://huggingface.co/collections/facebook/dinov2-6526c98554b3d2576e071ce3) collection.

> Click on the DINOv2 models in the right sidebar for more examples of how to apply DINOv2 to different vision tasks.

The example below demonstrates how to obtain an image embedding with [Pipeline](/docs/transformers/main/en/main_classes/pipelines#transformers.Pipeline) or the [AutoModel](/docs/transformers/main/en/model_doc/auto#transformers.AutoModel) class.

Pipeline

AutoModel

Copied

```
from transformers import pipeline

pipe = pipeline(
    task="image-classification",
    model="facebook/dinov2-small-imagenet1k-1-layer",
    device=0
)

pipe("https://huggingface.co/datasets/huggingface/documentation-images/resolve/main/pipeline-cat-chonk.jpeg")
```

Quantization reduces the memory burden of large models by representing the weights in a lower precision. Refer to the [Quantization](../quantization/overview) overview for more available quantization backends.

The example below uses [torchao](../quantization/torchao) to only quantize the weights to int4.

Copied

```
# pip install torchao
import requests
from PIL import Image
from torchao.quantization import Int4WeightOnlyConfig

from transformers import AutoImageProcessor, AutoModelForImageClassification, TorchAoConfig

url = 'http://images.cocodataset.org/val2017/000000039769.jpg'
image = Image.open(requests.get(url, stream=True).raw)

processor = AutoImageProcessor.from_pretrained('facebook/dinov2-giant-imagenet1k-1-layer')

quant_config = Int4WeightOnlyConfig(group_size=128)
quantization_config = TorchAoConfig(quant_type=quant_config)

model = AutoModelForImageClassification.from_pretrained(
    'facebook/dinov2-giant-imagenet1k-1-layer',
    device_map="auto",
    quantization_config=quantization_config
)

inputs = processor(images=image, return_tensors="pt").to(model.device)
outputs = model(**inputs)
logits = outputs.logits
predicted_class_idx = logits.argmax(-1).item()
print("Predicted class:", model.config.id2label[predicted_class_idx])
```

 

## Notes

* The example below shows how to split the output tensor into:

  + one embedding for the whole image, commonly referred to as a `CLS` token,
    useful for classification and retrieval
  + a set of local embeddings, one for each `14x14` patch of the input image,
    useful for dense tasks, such as semantic segmentation

  Copied

  ```
  from transformers import AutoImageProcessor, AutoModel
  from PIL import Image
  import requests

  url = 'http://images.cocodataset.org/val2017/000000039769.jpg'
  image = Image.open(requests.get(url, stream=True).raw)
  print(image.height, image.width)  # [480, 640]

  processor = AutoImageProcessor.from_pretrained('facebook/dinov2-base')
  model = AutoModel.from_pretrained('facebook/dinov2-base', device_map="auto")
  patch_size = model.config.patch_size

  inputs = processor(images=image, return_tensors="pt").to(model.device)
  print(inputs.pixel_values.shape)  # [1, 3, 224, 224]
  batch_size, rgb, img_height, img_width = inputs.pixel_values.shape
  num_patches_height, num_patches_width = img_height // patch_size, img_width // patch_size
  num_patches_flat = num_patches_height * num_patches_width

  outputs = model(**inputs)
  last_hidden_states = outputs[0]
  print(last_hidden_states.shape)  # [1, 1 + 256, 768]
  assert last_hidden_states.shape == (batch_size, 1 + num_patches_flat, model.config.hidden_size)

  cls_token = last_hidden_states[:, 0, :]
  patch_features = last_hidden_states[:, 1:, :].unflatten(1, (num_patches_height, num_patches_width))
  ```
* Use [torch.jit.trace](https://pytorch.org/docs/stable/generated/torch.jit.trace.html) to speedup inference.
  However, it will produce some mismatched elements. The difference between the original and traced model is 1e-4.

  Copied

  ```
  import torch
  from transformers import AutoImageProcessor, AutoModel
  from PIL import Image
  import requests

  url = 'http://images.cocodataset.org/val2017/000000039769.jpg'
  image = Image.open(requests.get(url, stream=True).raw)

  processor = AutoImageProcessor.from_pretrained('facebook/dinov2-base')
  model = AutoModel.from_pretrained('facebook/dinov2-base', device_map="auto")

  inputs = processor(images=image, return_tensors="pt").to(model.device)
  outputs = model(**inputs)
  last_hidden_states = outputs[0]

  # We have to force return_dict=False for tracing
  model.config.return_dict = False

  with torch.no_grad():
      traced_model = torch.jit.trace(model, [inputs.pixel_values])
      traced_outputs = traced_model(inputs.pixel_values)

  print((last_hidden_states - traced_outputs[0]).abs().max())
  ```

## Dinov2Config

### class transformers.Dinov2Config

  [< source >](https://github.com/huggingface/transformers/blob/main/src/transformers/models/dinov2/configuration_dinov2.py#L25) 

( transformers\_version: str | None = Nonearchitectures: list[str] | None = Noneoutput\_hidden\_states: bool | None = Falsereturn\_dict: bool | None = Truedtype: str | torch.dtype | None = Nonechunk\_size\_feed\_forward: int = 0is\_encoder\_decoder: bool = Falseid2label: dict[int, str] | dict[str, str] | None = Nonelabel2id: dict[str, int] | dict[str, str] | None = Noneproblem\_type: Literal['regression', 'single\_label\_classification', 'multi\_label\_classification'] | None = Nonehidden\_size: int = 768num\_hidden\_layers: int = 12num\_attention\_heads: int = 12mlp\_ratio: int = 4hidden\_act: str = 'gelu'hidden\_dropout\_prob: float | int = 0.0attention\_probs\_dropout\_prob: float | int = 0.0initializer\_range: float = 0.02layer\_norm\_eps: float = 1e-06image\_size: int | list[int] | tuple[int, int] = 224patch\_size: int | list[int] | tuple[int, int] = 14num\_channels: int = 3qkv\_bias: bool = Truelayerscale\_value: float = 1.0drop\_path\_rate: float | int = 0.0use\_swiglu\_ffn: bool = False\_out\_features: list[str] | None = None\_out\_indices: list[int] | None = Noneapply\_layernorm: bool = Truereshape\_hidden\_states: bool = Trueuse\_mask\_token: bool = True )

Parameters

* **hidden\_size** (`int`, *optional*, defaults to `768`) —
  Dimension of the hidden representations.
* **num\_hidden\_layers** (`int`, *optional*, defaults to `12`) —
  Number of hidden layers in the Transformer decoder.
* **num\_attention\_heads** (`int`, *optional*, defaults to `12`) —
  Number of attention heads for each attention layer in the Transformer decoder.
* **mlp\_ratio** (`int`, *optional*, defaults to `4`) —
  Ratio of the MLP hidden dim to the embedding dim.
* **hidden\_act** (`str`, *optional*, defaults to `gelu`) —
  The non-linear activation function (function or string) in the decoder. For example, `"gelu"`,
  `"relu"`, `"silu"`, etc.
* **hidden\_dropout\_prob** (`Union[float, int]`, *optional*, defaults to `0.0`) —
  The dropout probability for all fully connected layers in the embeddings, encoder, and pooler.
* **attention\_probs\_dropout\_prob** (`Union[float, int]`, *optional*, defaults to `0.0`) —
  The dropout ratio for the attention probabilities.
* **initializer\_range** (`float`, *optional*, defaults to `0.02`) —
  The standard deviation of the truncated\_normal\_initializer for initializing all weight matrices.
* **layer\_norm\_eps** (`float`, *optional*, defaults to `1e-06`) —
  The epsilon used by the layer normalization layers.
* **image\_size** (`Union[int, list[int], tuple[int, int]]`, *optional*, defaults to `224`) —
  The size (resolution) of each image.
* **patch\_size** (`Union[int, list[int], tuple[int, int]]`, *optional*, defaults to `14`) —
  The size (resolution) of each patch.
* **num\_channels** (`int`, *optional*, defaults to `3`) —
  The number of input channels.
* **qkv\_bias** (`bool`, *optional*, defaults to `True`) —
  Whether to add a bias to the queries, keys and values.
* **layerscale\_value** (`float`, *optional*, defaults to 1.0) —
  Initial value to use for layer scale.
* **drop\_path\_rate** (`Union[float, int]`, *optional*, defaults to `0.0`) —
  Drop path rate for the patch fusion.
* **use\_swiglu\_ffn** (`bool`, *optional*, defaults to `False`) —
  Whether to use the SwiGLU feedforward neural network.
* **apply\_layernorm** (`bool`, *optional*, defaults to `True`) —
  Whether to apply layer normalization to the feature maps in case the model is used as backbone.
* **reshape\_hidden\_states** (`bool`, *optional*, defaults to `True`) —
  Whether to reshape the feature maps to 4D tensors of shape `(batch_size, hidden_size, height, width)` in
  case the model is used as backbone. If `False`, the feature maps will be 3D tensors of shape `(batch_size, seq_len, hidden_size)`.
* **use\_mask\_token** (`bool`, *optional*, defaults to `True`) —
  Whether to use mask\_token in embeddings.

This is the configuration class to store the configuration of a Dinov2Model. It is used to instantiate a Dinov2
model according to the specified arguments, defining the model architecture. Instantiating a configuration with the
defaults will yield a similar configuration to that of the [facebook/dinov2-base](https://huggingface.co/facebook/dinov2-base)

Configuration objects inherit from [PreTrainedConfig](/docs/transformers/main/en/main_classes/configuration#transformers.PreTrainedConfig) and can be used to control the model outputs. Read the
documentation from [PreTrainedConfig](/docs/transformers/main/en/main_classes/configuration#transformers.PreTrainedConfig) for more information.

Example:

Copied

```
>>> from transformers import Dinov2Config, Dinov2Model

>>> # Initializing a Dinov2 dinov2-base style configuration
>>> configuration = Dinov2Config()

>>> # Initializing a model (with random weights) from the dinov2-base style configuration
>>> model = Dinov2Model(configuration)

>>> # Accessing the model configuration
>>> configuration = model.config
```

## Dinov2Model

### class transformers.Dinov2Model

  [< source >](https://github.com/huggingface/transformers/blob/main/src/transformers/models/dinov2/modeling_dinov2.py#L386) 

( config: Dinov2Config )

Parameters

* **config** ([Dinov2Config](/docs/transformers/main/en/model_doc/dinov2#transformers.Dinov2Config)) —
  Model configuration class with all the parameters of the model. Initializing with a config file does not
  load the weights associated with the model, only the configuration. Check out the
  [from\_pretrained()](/docs/transformers/main/en/main_classes/model#transformers.PreTrainedModel.from_pretrained) method to load the model weights.

The bare Dinov2 Model outputting raw hidden-states without any specific head on top.

This model inherits from [PreTrainedModel](/docs/transformers/main/en/main_classes/model#transformers.PreTrainedModel). Check the superclass documentation for the generic methods the
library implements for all its model (such as downloading or saving, resizing the input embeddings, pruning heads
etc.)

This model is also a PyTorch [torch.nn.Module](https://pytorch.org/docs/stable/nn.html#torch.nn.Module) subclass.
Use it as a regular PyTorch Module and refer to the PyTorch documentation for all matter related to general usage
and behavior.

#### forward

  [< source >](https://github.com/huggingface/transformers/blob/main/src/transformers/models/dinov2/modeling_dinov2.py#L395) 

( pixel\_values: typing.Optional[torch.Tensor] = Nonebool\_masked\_pos: typing.Optional[torch.Tensor] = Noneattention\_mask: typing.Optional[torch.Tensor] = None\*\*kwargs: \*<class 'transformers.utils.generic.TransformersKwargs'> ) → export const metadata = 'undefined';[BaseModelOutputWithPooling](/docs/transformers/main/en/main_classes/output#transformers.modeling_outputs.BaseModelOutputWithPooling) or `tuple(torch.FloatTensor)`

Parameters

* **pixel\_values** (`torch.Tensor` of shape `(batch_size, num_channels, image_size, image_size)`, *optional*) —
  The tensors corresponding to the input images. Pixel values can be obtained using
  [BitImageProcessor](/docs/transformers/main/en/model_doc/bit#transformers.BitImageProcessor). See [BitImageProcessor.**call**()](/docs/transformers/main/en/model_doc/molmo2#transformers.Molmo2ImageProcessor.__call__) for details (`processor_class` uses
  [BitImageProcessor](/docs/transformers/main/en/model_doc/bit#transformers.BitImageProcessor) for processing images).
* **bool\_masked\_pos** (`torch.BoolTensor` of shape `(batch_size, sequence_length)`) —
  Boolean masked positions. Indicates which patches are masked (1) and which aren’t (0). Only relevant for
  pre-training.
* **attention\_mask** (`torch.Tensor` of shape `(batch_size, sequence_length)`, *optional*) —
  Mask to avoid performing attention on padding token indices. Mask values selected in `[0, 1]`:
  + 1 for tokens that are **not masked**,
  + 0 for tokens that are **masked**.

  [What are attention masks?](../glossary#attention-mask)

  

Returns

export const metadata = 'undefined';

[BaseModelOutputWithPooling](/docs/transformers/main/en/main_classes/output#transformers.modeling_outputs.BaseModelOutputWithPooling) or `tuple(torch.FloatTensor)`

export const metadata = 'undefined';

A [BaseModelOutputWithPooling](/docs/transformers/main/en/main_classes/output#transformers.modeling_outputs.BaseModelOutputWithPooling) or a tuple of
`torch.FloatTensor` (if `return_dict=False` is passed or when `config.return_dict=False`) comprising various
elements depending on the configuration ([Dinov2Config](/docs/transformers/main/en/model_doc/dinov2#transformers.Dinov2Config)) and inputs.

The [Dinov2Model](/docs/transformers/main/en/model_doc/dinov2#transformers.Dinov2Model) forward method, overrides the `__call__` special method.

> Although the recipe for forward pass needs to be defined within this function, one should call the `Module` instance afterwards instead of this since the former takes care of running the pre and post processing steps while
> the latter silently ignores them.

* **last\_hidden\_state** (`torch.FloatTensor` of shape `(batch_size, sequence_length, hidden_size)`) — Sequence of hidden-states at the output of the last layer of the model.
* **pooler\_output** (`torch.FloatTensor` of shape `(batch_size, hidden_size)`) — Last layer hidden-state of the first token of the sequence (classification token) after further processing
  through the layers used for the auxiliary pretraining task. E.g. for BERT-family of models, this returns
  the classification token after processing through a linear layer and a tanh activation function. The linear
  layer weights are trained from the next sentence prediction (classification) objective during pretraining.
* **hidden\_states** (`tuple(torch.FloatTensor)`, *optional*, returned when `output_hidden_states=True` is passed or when `config.output_hidden_states=True`) — Tuple of `torch.FloatTensor` (one for the output of the embeddings, if the model has an embedding layer, +
  one for the output of each layer) of shape `(batch_size, sequence_length, hidden_size)`.

  Hidden-states of the model at the output of each layer plus the optional initial embedding outputs.
* **attentions** (`tuple(torch.FloatTensor)`, *optional*, returned when `output_attentions=True` is passed or when `config.output_attentions=True`) — Tuple of `torch.FloatTensor` (one for each layer) of shape `(batch_size, num_heads, sequence_length, sequence_length)`.

  Attentions weights after the attention softmax, used to compute the weighted average in the self-attention
  heads.

Example:

Copied

## Dinov2ForImageClassification

### class transformers.Dinov2ForImageClassification

  [< source >](https://github.com/huggingface/transformers/blob/main/src/transformers/models/dinov2/modeling_dinov2.py#L432) 

( config: Dinov2Config )

Parameters

* **config** ([Dinov2Config](/docs/transformers/main/en/model_doc/dinov2#transformers.Dinov2Config)) —
  Model configuration class with all the parameters of the model. Initializing with a config file does not
  load the weights associated with the model, only the configuration. Check out the
  [from\_pretrained()](/docs/transformers/main/en/main_classes/model#transformers.PreTrainedModel.from_pretrained) method to load the model weights.

Dinov2 Model transformer with an image classification head on top (a linear layer on top of the final hidden state
of the [CLS] token) e.g. for ImageNet.

This model inherits from [PreTrainedModel](/docs/transformers/main/en/main_classes/model#transformers.PreTrainedModel). Check the superclass documentation for the generic methods the
library implements for all its model (such as downloading or saving, resizing the input embeddings, pruning heads
etc.)

This model is also a PyTorch [torch.nn.Module](https://pytorch.org/docs/stable/nn.html#torch.nn.Module) subclass.
Use it as a regular PyTorch Module and refer to the PyTorch documentation for all matter related to general usage
and behavior.

#### forward

  [< source >](https://github.com/huggingface/transformers/blob/main/src/transformers/models/dinov2/modeling_dinov2.py#L445) 

( pixel\_values: typing.Optional[torch.Tensor] = Nonelabels: typing.Optional[torch.Tensor] = Noneattention\_mask: typing.Optional[torch.Tensor] = None\*\*kwargs: \*<class 'transformers.utils.generic.TransformersKwargs'> ) → export const metadata = 'undefined';[ImageClassifierOutput](/docs/transformers/main/en/main_classes/output#transformers.modeling_outputs.ImageClassifierOutput) or `tuple(torch.FloatTensor)`

Parameters

* **pixel\_values** (`torch.Tensor` of shape `(batch_size, num_channels, image_size, image_size)`, *optional*) —
  The tensors corresponding to the input images. Pixel values can be obtained using
  [BitImageProcessor](/docs/transformers/main/en/model_doc/bit#transformers.BitImageProcessor). See [BitImageProcessor.**call**()](/docs/transformers/main/en/model_doc/molmo2#transformers.Molmo2ImageProcessor.__call__) for details (`processor_class` uses
  [BitImageProcessor](/docs/transformers/main/en/model_doc/bit#transformers.BitImageProcessor) for processing images).
* **labels** (`torch.LongTensor` of shape `(batch_size,)`, *optional*) —
  Labels for computing the image classification/regression loss. Indices should be in `[0, ..., config.num_labels - 1]`. If `config.num_labels == 1` a regression loss is computed (Mean-Square loss), If
  `config.num_labels > 1` a classification loss is computed (Cross-Entropy).
* **attention\_mask** (`torch.Tensor` of shape `(batch_size, sequence_length)`, *optional*) —
  Mask to avoid performing attention on padding token indices. Mask values selected in `[0, 1]`:
  + 1 for tokens that are **not masked**,
  + 0 for tokens that are **masked**.

  [What are attention masks?](../glossary#attention-mask)

  

Returns

export const metadata = 'undefined';

[ImageClassifierOutput](/docs/transformers/main/en/main_classes/output#transformers.modeling_outputs.ImageClassifierOutput) or `tuple(torch.FloatTensor)`

export const metadata = 'undefined';

A [ImageClassifierOutput](/docs/transformers/main/en/main_classes/output#transformers.modeling_outputs.ImageClassifierOutput) or a tuple of
`torch.FloatTensor` (if `return_dict=False` is passed or when `config.return_dict=False`) comprising various
elements depending on the configuration ([Dinov2Config](/docs/transformers/main/en/model_doc/dinov2#transformers.Dinov2Config)) and inputs.

The [Dinov2ForImageClassification](/docs/transformers/main/en/model_doc/dinov2#transformers.Dinov2ForImageClassification) forward method, overrides the `__call__` special method.

> Although the recipe for forward pass needs to be defined within this function, one should call the `Module` instance afterwards instead of this since the former takes care of running the pre and post processing steps while
> the latter silently ignores them.

* **loss** (`torch.FloatTensor` of shape `(1,)`, *optional*, returned when `labels` is provided) — Classification (or regression if config.num\_labels==1) loss.
* **logits** (`torch.FloatTensor` of shape `(batch_size, config.num_labels)`) — Classification (or regression if config.num\_labels==1) scores (before SoftMax).
* **hidden\_states** (`tuple(torch.FloatTensor)`, *optional*, returned when `output_hidden_states=True` is passed or when `config.output_hidden_states=True`) — Tuple of `torch.FloatTensor` (one for the output of the embeddings, if the model has an embedding layer, +
  one for the output of each stage) of shape `(batch_size, sequence_length, hidden_size)`. Hidden-states
  (also called feature maps) of the model at the output of each stage.
* **attentions** (`tuple(torch.FloatTensor)`, *optional*, returned when `output_attentions=True` is passed or when `config.output_attentions=True`) — Tuple of `torch.FloatTensor` (one for each layer) of shape `(batch_size, num_heads, patch_size, sequence_length)`.

  Attentions weights after the attention softmax, used to compute the weighted average in the self-attention
  heads.

Example:

Copied

```
>>> from transformers import AutoImageProcessor, Dinov2ForImageClassification
>>> import torch
>>> from datasets import load_dataset

>>> dataset = load_dataset("huggingface/cats-image")
>>> image = dataset["test"]["image"][0]

>>> image_processor = AutoImageProcessor.from_pretrained("facebook/dinov2-base")
>>> model = Dinov2ForImageClassification.from_pretrained("facebook/dinov2-base")

>>> inputs = image_processor(image, return_tensors="pt")

>>> with torch.no_grad():
...     logits = model(**inputs).logits

>>> # model predicts one of the 1000 ImageNet classes
>>> predicted_label = logits.argmax(-1).item()
>>> print(model.config.id2label[predicted_label])
...
```

 [Update on GitHub](https://github.com/huggingface/transformers/blob/main/docs/source/en/model_doc/dinov2.md) 

{
\_\_sveltekit\_19rr1uf = {
base: "/docs/transformers/main/en",
assets: "/docs/transformers/main/en"
};
const element = document.currentScript.parentElement;
Promise.all([
import("/docs/transformers/main/en/\_app/immutable/entry/start.BNx-9rNM.js"),
import("/docs/transformers/main/en/\_app/immutable/entry/app.oAFDFA-X.js")
]).then(([kit, app]) => {
kit.start(app, element, {
node\_ids: [0, 145],
data: [null,null],
form: null,
error: null
});
});
}

[←DiNAT](/docs/transformers/main/en/model_doc/dinat) [DINOv2 with Registers→](/docs/transformers/main/en/model_doc/dinov2_with_registers)

[DINOv2](#dinov2)[Notes](#notes)[Dinov2Config](#transformers.Dinov2Config)[Dinov2Model](#transformers.Dinov2Model)[Dinov2ForImageClassification](#transformers.Dinov2ForImageClassification)

<a id="ingface-transformers-main-docs-source-en-model-doc-dinov3-md"></a>

## Source: https://raw.githubusercontent.com/huggingface/transformers/main/docs/source/en/model_doc/dinov3.md

<!--Copyright 2025 The HuggingFace Team. All rights reserved.

Licensed under the Apache License, Version 2.0 (the "License"); you may not use this file except in compliance with
the License. You may obtain a copy of the License at

http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software distributed under the License is distributed on
an "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the License for the
specific language governing permissions and limitations under the License.
-->
*This model was published in HF papers on 2025-08-13 and contributed to Hugging Face Transformers on 2025-08-14.*

<div style="float: right;">
    <div class="flex flex-wrap space-x-1">
        <img alt="FlashAttention" src="https://img.shields.io/badge/%E2%9A%A1%EF%B8%8E%20FlashAttention-eae0c8?style=flat">
        <img alt="SDPA" src="https://img.shields.io/badge/SDPA-DE3412?style=flat&logo=pytorch&logoColor=white">
    </div>
</div>

# DINOv3

[DINOv3](https://huggingface.co/papers/2508.10104) is a family of versatile vision foundation models that outperforms the specialized state of the art across a broad range of settings, without fine-tuning. DINOv3 produces high-quality dense features that achieve outstanding performance on various vision tasks, significantly surpassing previous self- and weakly-supervised foundation models.

You can find all the original DINOv3 checkpoints under the [DINOv3](https://huggingface.co/collections/facebook/dinov3-68924841bd6b561778e31009) collection.

> [!TIP]
> Click on the DINOv3 models in the right sidebar for more examples of how to apply DINOv3 to different vision tasks.

The example below demonstrates how to obtain an image embedding with [`Pipeline`] or the [`AutoModel`] class.

<hfoptions id="usage">
<hfoption id="Pipeline">

```python
from transformers import pipeline


pipe = pipeline(
    task="image-feature-extraction",
    model="facebook/dinov3-vits16-pretrain-lvd1689m",
)

pipe("https://huggingface.co/datasets/huggingface/documentation-images/resolve/main/pipeline-cat-chonk.jpeg")
```

</hfoption>
<hfoption id="AutoModel">

```python
import torch

from transformers import AutoImageProcessor, AutoModel
from transformers.image_utils import load_image


url = "http://images.cocodataset.org/val2017/000000039769.jpg"
image = load_image(url)

processor = AutoImageProcessor.from_pretrained("facebook/dinov3-vits16-pretrain-lvd1689m")
model = AutoModel.from_pretrained(
    "facebook/dinov3-vits16-pretrain-lvd1689m",
    device_map="auto",
    attn_implementation="sdpa"
)

inputs = processor(images=image, return_tensors="pt").to(model.device)
with torch.inference_mode():
    outputs = model(**inputs)

pooled_output = outputs.pooler_output
print("Pooled output shape:", pooled_output.shape)
```

</hfoption>
</hfoptions>

Quantization reduces the memory burden of large models by representing the weights in a lower precision. Refer to the [Quantization](../quantization/overview) overview for more available quantization backends.

The example below uses [torchao](../quantization/torchao) to only quantize the weights to int4.

```python
# pip install torchao
import torch
from torchao.quantization import Int4WeightOnlyConfig

from transformers import AutoImageProcessor, AutoModel, TorchAoConfig
from transformers.image_utils import load_image


url = "http://images.cocodataset.org/val2017/000000039769.jpg"
image = load_image(url)

processor = AutoImageProcessor.from_pretrained("facebook/dinov3-vitsplus-pretrain-lvd1689m")

quant_type = Int4WeightOnlyConfig(group_size=128)
quantization_config = TorchAoConfig(quant_type=quant_type)

model = AutoModel.from_pretrained(
    "facebook/dinov3-vit7b16-pretrain-lvd1689m",
    device_map="auto",
    quantization_config=quantization_config
)

inputs = processor(images=image, return_tensors="pt").to(model.device)
with torch.inference_mode():
    outputs = model(**inputs)

pooled_output = outputs.pooler_output
print("Pooled output shape:", pooled_output.shape)
```

## Notes

- The example below shows how to split the output tensor into:
  - one embedding for the whole image, commonly referred to as a `CLS` token,
    useful for classification and retrieval
  - register tokens - learnable embeddings that act as dedicated “memory slots” for global information,
    they reduce high-norm artifacts in patch tokens, yielding cleaner attention maps and better
    performance on dense prediction tasks.
  - a set of local embeddings, one for each `16x16` patch of the input image,
    useful for dense tasks, such as semantic segmentation

  ```py
  import torch
  from transformers import AutoImageProcessor, AutoModel
  from transformers.image_utils import load_image

  url = "http://images.cocodataset.org/val2017/000000039769.jpg"
  image = load_image(url)
  print("Image size:", image.height, image.width)  # [480, 640]

  processor = AutoImageProcessor.from_pretrained("facebook/dinov3-vits16-pretrain-lvd1689m")
  model = AutoModel.from_pretrained("facebook/dinov3-vits16-pretrain-lvd1689m", device_map="auto")
  patch_size = model.config.patch_size
  print("Patch size:", patch_size) # 16
  print("Num register tokens:", model.config.num_register_tokens) # 4

  inputs = processor(images=image, return_tensors="pt").to(model.device)
  print("Preprocessed image size:", inputs.pixel_values.shape)  # [1, 3, 224, 224]

  batch_size, _, img_height, img_width = inputs.pixel_values.shape
  num_patches_height, num_patches_width = img_height // patch_size, img_width // patch_size
  num_patches_flat = num_patches_height * num_patches_width

  with torch.inference_mode():
    outputs = model(**inputs)

  last_hidden_states = outputs.last_hidden_state
  print(last_hidden_states.shape)  # [1, 1 + 4 + 256, 384]
  assert last_hidden_states.shape == (batch_size, 1 + model.config.num_register_tokens + num_patches_flat, model.config.hidden_size)

  cls_token = last_hidden_states[:, 0, :]
  patch_features_flat = last_hidden_states[:, 1 + model.config.num_register_tokens:, :]
  patch_features = patch_features_flat.unflatten(1, (num_patches_height, num_patches_width))
  ```

## DINOv3ViTConfig

[[autodoc]] DINOv3ViTConfig

## DINOv3ConvNextConfig

[[autodoc]] DINOv3ConvNextConfig

## DINOv3ViTModel

[[autodoc]] DINOv3ViTModel
    - forward

## DINOv3ViTBackbone

[[autodoc]] DINOv3ViTBackbone

## DINOv3ConvNextModel

[[autodoc]] DINOv3ConvNextModel
    - forward

## DINOv3ViTImageProcessor

[[autodoc]] DINOv3ViTImageProcessor
    - preprocess

## DINOv3ConvNextBackbone

[[autodoc]] DINOv3ConvNextBackbone
    - forward


<a id="installed-api-introspected"></a>

## Installed Package API & Signatures (Introspected)

**Installed Version:** `5.21.0`  
**Local Package Path:** `C:\Users\emilb\Documents\GitHub\RayLabel\.pixi\envs\default\Lib\site-packages\transformers`

<a id="introspect-transformers"></a>
### `transformers`

<a id="introspect-transformers-autoimageprocessor"></a>
### `transformers.AutoImageProcessor`

```python
transformers.AutoImageProcessor()
```

This is a generic image processor class that will be instantiated as one of the image processor classes of the
    library when created with the [`AutoImageProcessor.from_pretrained`] class method.

    This class cannot be instantiated directly using `__init__()` (throws an error).

**Key Attributes & Methods:**

- `from_pretrained(pretrained_model_name_or_path, *inputs, **kwargs)`
- `register(config_class, slow_image_processor_class: type | None = None, fast_image_processor_class: type | None = None, image_processor_classes: dict[str, type] | None = None, exist_ok: bool = False)`


<a id="introspect-transformers-automodel"></a>
### `transformers.AutoModel`

```python
transformers.AutoModel(*args, **kwargs) -> None
```

This is a generic model class that will be instantiated as one of the base model classes of the library when created
    with the [`~AutoModel.from_pretrained`] class method or the [`~AutoModel.from_config`] class
    method.

    This class cannot be instantiated directly using `__init__()` (throws an error).

**Key Attributes & Methods:**

- `from_config(**kwargs)`
- `from_pretrained(*model_args, **kwargs)`
- `register(config_class, model_class, exist_ok=False) -> None`


<a id="introspect-transformers-dinov2model"></a>
### `transformers.Dinov2Model`

```python
transformers.Dinov2Model(config: transformers.models.dinov2.configuration_dinov2.Dinov2Config)
```

The bare Dinov2 Model outputting raw hidden-states without any specific head on top.

This model inherits from [`PreTrainedModel`]. Check the superclass documentation for the generic methods the
library implements for all its model (such as downloading or saving, resizing the input embeddings, pruning heads
etc.)

This model is also a PyTorch [torch.nn.Module](https://pytorch.org/docs/stable/nn.html#torch.nn.Module) subclass.

**Key Attributes & Methods:**

- `T_destination`
- `active_adapters(self) -> list[str]`
- `add_adapter(self, adapter_config, adapter_name: str | None = None) -> None`
- `add_model_tags(self, tags: list[str] | str) -> None`
- `add_module(self, name: str, module: Optional[ForwardRef('Module')]) -> None`
- `apply(self, fn: collections.abc.Callable[['Module'], None]) -> Self`
- `barrier_after_gathered_checkpoint_save(self, distributed_config: 'DistributedConfig | None') -> 'None'`
- `base_model`
- `base_model_prefix`
- `bfloat16(self) -> Self`
- `buffers(self, recurse: bool = True) -> collections.abc.Iterator[torch.Tensor]`
- `call_super_init`
- `can_generate() -> bool`
- `can_record_outputs`
- `children(self) -> collections.abc.Iterator['Module']`
- `compile(self, *args, **kwargs) -> None`
- `config_class(transformers_version: 'str | None' = None, architectures: 'list[str] | None' = None, output_hidden_states: 'bool | None' = False, return_dict: 'bool | None' = True, dtype: 'str | torch.dtype | None' = None, chunk_size_feed_forward: 'int' = 0, is_encoder_decoder: 'bool' = False, id2label: 'dict[int, str] | dict[str, str] | None' = None, label2id: 'dict[str, int] | dict[str, str] | None' = None, problem_type: "Literal['regression', 'single_label_classification', 'multi_label_classification'] | None" = None, *, hidden_size: int = 768, num_hidden_layers: int = 12, num_attention_heads: int = 12, mlp_ratio: int = 4, hidden_act: str = 'gelu', hidden_dropout_prob: float | int = 0.0, attention_probs_dropout_prob: float | int = 0.0, initializer_range: float = 0.02, layer_norm_eps: float = 1e-06, image_size: int | list[int] | tuple[int, int] = 224, patch_size: int | list[int] | tuple[int, int] = 14, num_channels: int = 3, qkv_bias: bool = True, layerscale_value: float = 1.0, drop_path_rate: float | int = 0.0, use_swiglu_ffn: bool = False, _out_features: list[str] | None = None, _out_indices: list[int] | None = None, apply_layernorm: bool = True, reshape_hidden_states: bool = True, use_mask_token: bool = True) -> None`
- `cpu(self) -> Self`
- `cuda(self, device: int | torch.device | None = None) -> Self`
- `delete_adapter(self, adapter_names: list[str] | str) -> None`


<a id="introspect-transformers-dinov2config"></a>
### `transformers.Dinov2Config`

```python
transformers.Dinov2Config(transformers_version: 'str | None' = None, architectures: 'list[str] | None' = None, output_hidden_states: 'bool | None' = False, return_dict: 'bool | None' = True, dtype: 'str | torch.dtype | None' = None, chunk_size_feed_forward: 'int' = 0, is_encoder_decoder: 'bool' = False, id2label: 'dict[int, str] | dict[str, str] | None' = None, label2id: 'dict[str, int] | dict[str, str] | None' = None, problem_type: "Literal['regression', 'single_label_classification', 'multi_label_classification'] | None" = None, *, hidden_size: int = 768, num_hidden_layers: int = 12, num_attention_heads: int = 12, mlp_ratio: int = 4, hidden_act: str = 'gelu', hidden_dropout_prob: float | int = 0.0, attention_probs_dropout_prob: float | int = 0.0, initializer_range: float = 0.02, layer_norm_eps: float = 1e-06, image_size: int | list[int] | tuple[int, int] = 224, patch_size: int | list[int] | tuple[int, int] = 14, num_channels: int = 3, qkv_bias: bool = True, layerscale_value: float = 1.0, drop_path_rate: float | int = 0.0, use_swiglu_ffn: bool = False, _out_features: list[str] | None = None, _out_indices: list[int] | None = None, apply_layernorm: bool = True, reshape_hidden_states: bool = True, use_mask_token: bool = True) -> None
```

This is the configuration class to store the configuration of a Dinov2Model. It is used to instantiate a Dinov2
model according to the specified arguments, defining the model architecture. Instantiating a configuration with the
defaults will yield a similar configuration to that of the [facebook/dinov2-base](https://huggingface.co/facebook/dinov2-base)

Configuration objects inherit from [`PreTrainedConfig`] and can be used to control the model outputs. Read the
documentation from [`PreTrainedConfig`] for more information.

**Key Attributes & Methods:**

- `allow_global_per_layer_attribute_access`
- `apply_layernorm`
- `architectures`
- `attention_probs_dropout_prob`
- `attribute_map`
- `base_config_key`
- `base_model_ep_plan`
- `base_model_fsdp_plan`
- `base_model_pp_plan`
- `base_model_tp_plan`
- `chunk_size_feed_forward`
- `convert_rope_params_to_dict(self: 'PreTrainedConfig', **kwargs) -> dict[str, typing.Any]`
- `default_config_fields()`
- `default_rope_type`
- `default_theta`
- `dict_dtype_to_str(self, d: 'dict[str, Any]') -> 'None'`
- `drop_path_rate`
- `dtype`
- `from_dict(config_dict: 'dict[str, Any]', **kwargs) -> 'SpecificPreTrainedConfigType'`
- `from_json_file(json_file: 'str | os.PathLike') -> 'SpecificPreTrainedConfigType'`

