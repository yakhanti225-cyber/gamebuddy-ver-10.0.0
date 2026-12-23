# FF-SH-009 FF_Water

Domain: surface · Blend: opaque · Shading: single_layer_water

Single Layer Water: add a SingleLayerWaterMaterial output node and wire Scattering/Absorption to it (manual step).

Graph: inputs → Custom node (`shaders/hlsl/FF_Water.ush`) → material pins

| Input | Name | Default |
|---|---|---|
| Node | WorldPos |  |
| Node | Time |  |
| Node | DepthDiff |  |
| Texture | DetailTex | T_Water_Detail |
| Vector | ScatterColor | [0.05, 0.35, 0.38] |
| Vector | AbsorbColor | [0.45, 0.09, 0.05] |
| Scalar | WaveStrength | 1 |
| Scalar | FoamWidthCm | 60 |
| MPC | WindDir | [1, 0.3, 0] |

| Custom output | Material pin | Type |
|---|---|---|
| return | BaseColor | float3 |
| Normal | Normal | float3 |
| Opacity | Opacity | float |
| Roughness | Roughness | float |
| Scattering | WaterScattering | float3 |
| Absorption | WaterAbsorption | float3 |
