# FF-SH-006 FF_RunicBlade

Domain: surface · Blend: opaque · Shading: default_lit

Drive ChargeLevel from the attack (dynamic material instance).

Graph: inputs → Custom node (`shaders/hlsl/FF_RunicBlade.ush`) → material pins

| Input | Name | Default |
|---|---|---|
| Node | UV |  |
| Node | Time |  |
| Texture | RuneTex | T_Rune_Channel |
| Vector | SteelColor | [0.42, 0.44, 0.47] |
| Vector | EnergyColor | [0.25, 0.55, 0.9] |
| Scalar | FlowSpeed | 0.45 |
| Scalar | ChargeLevel | 0.6 |
| Scalar | EmissiveIntensity | 4 |

| Custom output | Material pin | Type |
|---|---|---|
| return | BaseColor | float3 |
| Emissive | EmissiveColor | float3 |
| Metallic | Metallic | float |
| Roughness | Roughness | float |
