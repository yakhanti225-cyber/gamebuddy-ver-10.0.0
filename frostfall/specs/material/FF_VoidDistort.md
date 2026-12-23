# FF-SH-011 FF_VoidDistort

Domain: surface · Blend: translucent · Shading: unlit

Darkness reads by occlusion and lens bend. Refraction pin expects an IOR-style value; tune in engine.

Graph: inputs → Custom node (`shaders/hlsl/FF_VoidDistort.ush`) → material pins

| Input | Name | Default |
|---|---|---|
| Node | UV |  |
| Node | Time |  |
| Texture | VeinTex | T_Void_Vein |
| Vector | RimColor | [0.2, 0.09, 0.28] |
| Scalar | SwirlSpeed | 0.5 |
| Scalar | CoreRadius | 0.42 |
| Scalar | DistortStrength | 0.35 |

| Custom output | Material pin | Type |
|---|---|---|
| return | EmissiveColor | float3 |
| Opacity | Opacity | float |
| Refraction | Refraction | float2 |
