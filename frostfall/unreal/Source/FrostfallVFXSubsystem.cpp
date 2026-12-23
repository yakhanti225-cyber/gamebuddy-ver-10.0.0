#include "FrostfallVFXSubsystem.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "GameFramework/Pawn.h"

UNiagaraComponent* UFrostfallVFXSubsystem::PlayCue(const FFrostfallVfxCue& Cue)
{
	UWorld* World = GetWorld();
	if (!World || World->GetNetMode() == NM_DedicatedServer || !Cue.System) { return nullptr; }

	const double Now = World->GetTimeSeconds();
	if (Now >= NextPurge)
	{
		for (auto It = Played.CreateIterator(); It; ++It) { if (It.Value() < Now) { It.RemoveCurrent(); } }
		NextPurge = Now + 5.0;
	}
	// Predicted and replicated copies of the same hit share this key, so it plays once.
	const uint32 Who = Cue.Instigator ? Cue.Instigator->GetUniqueID() : 0u;
	const uint64 Key = (uint64(HashCombine(Who, GetTypeHash(Cue.SubIndex))) << 32) | uint32(Cue.EventId);
	if (Played.Contains(Key)) { return nullptr; }
	Played.Add(Key, Now + 10.0);

	const APawn* Pawn = Cast<APawn>(Cue.Instigator);
	const bool bOwn = Pawn && Pawn->IsLocallyControlled();
	const float Density = Cue.bGameplayTelegraph ? 1.0f : ParticleDensity * (bOwn ? 1.0f : OtherPlayersDensity);

	UNiagaraComponent* Comp = UNiagaraFunctionLibrary::SpawnSystemAtLocation(
		World, Cue.System, Cue.Location, FVector(Cue.Direction).Rotation(), FVector::OneVector,
		/*bAutoDestroy*/ true, /*bAutoActivate*/ false, ENCPoolMethod::AutoRelease, /*bPreCullCheck*/ !Cue.bGameplayTelegraph);
	if (!Comp) { return nullptr; }
	Comp->SetVariableVec3(FName("User.Direction"), FVector(Cue.Direction));
	Comp->SetVariableFloat(FName("User.Severity"), Cue.Severity);
	Comp->SetVariableFloat(FName("User.WeaponWeight"), Cue.WeaponWeight);
	Comp->SetVariableInt(FName("User.SurfaceType"), Cue.SurfaceType);
	Comp->SetVariableFloat(FName("User.DensityScale"), Density);
	Comp->Activate();
	return Comp;
}
