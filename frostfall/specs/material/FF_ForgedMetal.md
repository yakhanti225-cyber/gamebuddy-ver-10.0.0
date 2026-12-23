# FF-SH-005 FF_ForgedMetal

Domain: surface · Blend: opaque · Shading: default_lit

CurvatureTex is baked per mesh; the default is flat grey.

Graph: inputs → Custom node (`shaders/hlsl/FF_ForgedMetal.ush`) → material pins

| Input | Name | Default |
|---|---|---|
| Node | UV |  |
| Texture | MetalTex | T_Metal_Forged |
| Texture | CurvatureTex | T_Curvature_Default |
| Vector | MetalColor | [0.52, 0.5, 0.47] |
| Vector | GrimeColor | [0.055, 0.04, 0.028] |
| Scalar | Tiling | 2 |
| Scalar | EdgeWear | 0.15 |
| Scalar | GrimeAmount | 0.8 |
| Scalar | RoughnessBase | 0.45 |
| Scalar | HammerStrength | 0.5 |
| MPC | Wetness | 0 |

| Custom output | Material pin | Type |
|---|---|---|
| return | BaseColor | float3 |
| Metallic | Metallic | float |
| Roughness | Roughness | float |
| Normal | Normal | float3 |
