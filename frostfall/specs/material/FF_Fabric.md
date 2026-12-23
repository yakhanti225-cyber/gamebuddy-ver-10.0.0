# FF-SH-004 FF_Fabric

Domain: surface · Blend: opaque · Shading: cloth

Cloth shading model: FuzzColor=SubsurfaceColor pin, Cloth=CustomData0.

Graph: inputs → Custom node (`shaders/hlsl/FF_Fabric.ush`) → material pins

| Input | Name | Default |
|---|---|---|
| Node | UV |  |
| Node | NormalWS |  |
| Node | CameraVector |  |
| Texture | WeaveTex | T_Fabric_Weave |
| Vector | BaseTint | [0.1, 0.13, 0.2] |
| Vector | SheenColor | [0.35, 0.38, 0.5] |
| Scalar | SheenPower | 3 |
| Scalar | FuzzAmount | 1 |
| Scalar | WeaveTiling | 10 |
| Scalar | WeaveStrength | 0.6 |
| MPC | Wetness | 0 |
| MPC | Snow | 0 |

| Custom output | Material pin | Type |
|---|---|---|
| return | BaseColor | float3 |
| FuzzColor | SubsurfaceColor | float3 |
| Cloth | CustomData0 | float |
| Roughness | Roughness | float |
| Normal | Normal | float3 |
