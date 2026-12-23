# FF-SH-003 FF_Hair

Domain: surface · Blend: masked · Shading: hair

Card hair. Needs r.HairStrands off for cards; use dithered AA.

Graph: inputs → Custom node (`shaders/hlsl/FF_Hair.ush`) → material pins

| Input | Name | Default |
|---|---|---|
| Node | UV |  |
| Texture | StrandTex | T_Hair_Strand |
| Vector | RootColor | [0.05, 0.03, 0.02] |
| Vector | TipColor | [0.24, 0.15, 0.08] |
| Scalar | StrandTiling | 3 |
| Scalar | TangentJitter | 0.35 |
| Scalar | RoughnessBase | 0.38 |
| Scalar | Transmission | 0.6 |
| MPC | Wetness | 0 |

| Custom output | Material pin | Type |
|---|---|---|
| return | BaseColor | float3 |
| Tangent | Normal | float3 |
| Roughness | Roughness | float |
| Specular | Specular | float |
| Backlit | Backlit | float |
| OpacityMask | OpacityMask | float |
