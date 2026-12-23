# FF-SH-007 FF_TerrainSnow

Domain: surface · Blend: opaque · Shading: default_lit

Height-blended soil/rock/snow. Footprint comes from a render target. Height pin is raw 0..1: scale before using as depth offset.

Graph: inputs → Custom node (`shaders/hlsl/FF_TerrainSnow.ush`) → material pins

| Input | Name | Default |
|---|---|---|
| Node | WorldPos |  |
| Node | NormalWS |  |
| Texture | SoilTex | T_Terrain_Soil |
| Texture | RockTex | T_Terrain_Rock |
| Scalar | TileSizeCm | 256 |
| Scalar | Footprint | 0 |
| MPC | Snow | 0 |

| Custom output | Material pin | Type |
|---|---|---|
| return | BaseColor | float3 |
| Roughness | Roughness | float |
| Height | (unconnected) | float |
