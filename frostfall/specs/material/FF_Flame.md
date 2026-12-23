# FF-SH-010 FF_Flame

Domain: surface · Blend: translucent · Shading: unlit

Sprite/mesh flame for Niagara. Keep screen coverage small: translucent overdraw.

Graph: inputs → Custom node (`shaders/hlsl/FF_Flame.ush`) → material pins

| Input | Name | Default |
|---|---|---|
| Node | UV |  |
| Node | Time |  |
| Texture | FlowTex | T_Flame_Flow |
| Scalar | RiseSpeed | 0.9 |
| Scalar | Turbulence | 0.35 |
| Scalar | LifeAlpha | 1 |
| Scalar | EmissiveIntensity | 1.8 |

| Custom output | Material pin | Type |
|---|---|---|
| return | EmissiveColor | float3 |
| Opacity | Opacity | float |
