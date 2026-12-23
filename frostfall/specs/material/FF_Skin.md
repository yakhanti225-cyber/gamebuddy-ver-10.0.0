# FF-SH-001 FF_Skin

Domain: surface · Blend: opaque · Shading: subsurface_profile

Assign a Subsurface Profile asset; Opacity drives scatter thickness. Body morphs share UVs, so no per-shape material.

Graph: inputs → Custom node (`shaders/hlsl/FF_Skin.ush`) → material pins

| Input | Name | Default |
|---|---|---|
| Node | UV |  |
| Texture | MicroTex | T_Skin_Micro |
| Texture | ThicknessTex | T_Skin_Thickness |
| Vector | BaseTint | [0.62, 0.4, 0.31] |
| Vector | Undertone | [0.75, 0.38, 0.34] |
| Scalar | UndertoneAmount | 0.35 |
| Scalar | Melanin | 0.1 |
| Scalar | MicroTiling | 6 |
| Scalar | MicroStrength | 0.45 |
| Scalar | PoreDepth | 0.18 |
| Scalar | RoughnessBase | 0.48 |
| Scalar | OilAmount | 0.6 |
| Vector | ScatterColor | [0.8, 0.18, 0.1] |
| Scalar | ScatterAmount | 0.7 |
| MPC | Wetness | 0 |

| Custom output | Material pin | Type |
|---|---|---|
| return | BaseColor | float3 |
| Roughness | Roughness | float |
| Specular | Specular | float |
| Normal | Normal | float3 |
| Scatter | SubsurfaceColor | float3 |
| Opacity | Opacity | float |
