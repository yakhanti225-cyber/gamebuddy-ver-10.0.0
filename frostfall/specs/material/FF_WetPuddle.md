# FF-SH-008 FF_WetPuddle

Domain: surface · Blend: opaque · Shading: default_lit

Drying is handled by the weather controller ramping Wetness/PuddleLevel down at different rates.

Graph: inputs → Custom node (`shaders/hlsl/FF_WetPuddle.ush`) → material pins

| Input | Name | Default |
|---|---|---|
| Node | WorldPos |  |
| Node | NormalWS |  |
| Node | Time |  |
| Texture | GroundTex | T_Terrain_Soil |
| Scalar | TileSizeCm | 256 |
| Scalar | Porosity | 0.8 |
| MPC | Wetness | 0 |
| MPC | PuddleLevel | 0 |
| MPC | RainIntensity | 0 |

| Custom output | Material pin | Type |
|---|---|---|
| return | BaseColor | float3 |
| Roughness | Roughness | float |
| Normal | Normal | float3 |
| Specular | Specular | float |
