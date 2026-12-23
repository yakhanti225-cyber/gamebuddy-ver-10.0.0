# FF-SH-012 FF_FilmicPost

Domain: post_process · Blend: opaque · Shading: unlit

Blendable location: before tonemapping. ImpactFrame is pulsed for 1-2 frames by gameplay cue.

Graph: inputs → Custom node (`shaders/hlsl/FF_FilmicPost.ush`) → material pins

| Input | Name | Default |
|---|---|---|
| Node | UV |  |
| Node | SceneColor |  |
| Vector | ShadowTint | [0.86, 0.95, 1.12] |
| Vector | HighlightTint | [1.08, 1.0, 0.9] |
| Scalar | Saturation | 0.92 |
| Scalar | Vignette | 0.22 |
| Scalar | DamageAmount | 0 |
| Scalar | ImpactFrame | 0 |
| Scalar | FlashIntensity | 1 |

| Custom output | Material pin | Type |
|---|---|---|
| return | EmissiveColor | float3 |
