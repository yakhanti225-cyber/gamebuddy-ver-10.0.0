# FF-SH-002 FF_Eye

Domain: surface · Blend: opaque · Shading: default_lit

Parallax cornea refraction on a sphere with planar UVs; tear line is analytic.

Graph: inputs → Custom node (`shaders/hlsl/FF_Eye.ush`) → material pins

| Input | Name | Default |
|---|---|---|
| Node | UV |  |
| Node | ViewTS |  |
| Texture | IrisTex | T_Eye_IrisFiber |
| Vector | IrisColor | [0.18, 0.3, 0.38] |
| Scalar | IrisRadius | 0.19 |
| Scalar | IrisDepth | 0.06 |
| Scalar | IOR | 1.376 |
| Scalar | PupilSize | 0.32 |
| Scalar | TearAmount | 0.8 |

| Custom output | Material pin | Type |
|---|---|---|
| return | BaseColor | float3 |
| Roughness | Roughness | float |
| Specular | Specular | float |
