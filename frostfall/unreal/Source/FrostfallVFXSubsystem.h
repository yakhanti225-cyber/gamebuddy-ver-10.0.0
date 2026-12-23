// Presentation only: gameplay decides hits, this shows them. NOT compiled yet.
// Build.cs dependencies: "Core", "CoreUObject", "Engine", "Niagara".
#pragma once
#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "FrostfallVFXSubsystem.generated.h"

class UNiagaraSystem;
class UNiagaraComponent;

/** One replicated gameplay event. Particles are never sent over the network. */
USTRUCT(BlueprintType)
struct FFrostfallVfxCue
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite) int32 EventId = 0;     // server assigned, unique per instigator
	UPROPERTY(EditAnywhere, BlueprintReadWrite) uint8 SubIndex = 0;    // multi-hit skills
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<AActor> Instigator = nullptr;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<UNiagaraSystem> System = nullptr;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector_NetQuantize Location = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector_NetQuantizeNormal Direction = FVector::ForwardVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Severity = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float WeaponWeight = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) uint8 SurfaceType = 0;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bGameplayTelegraph = false; // never reduced or culled
};

UCLASS()
class UFrostfallVFXSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()
public:
	/** Returns null when the event was already played or there is nothing to draw (dedicated server). */
	UFUNCTION(BlueprintCallable, Category = "Frostfall|VFX")
	UNiagaraComponent* PlayCue(const FFrostfallVfxCue& Cue);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Frostfall|VFX") float ParticleDensity = 1.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Frostfall|VFX") float OtherPlayersDensity = 0.35f;

private:
	TMap<uint64, double> Played; // key -> expiry time
	double NextPurge = 0.0;
};
