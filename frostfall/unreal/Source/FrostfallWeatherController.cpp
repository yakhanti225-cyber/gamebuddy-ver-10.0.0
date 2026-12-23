#include "FrostfallWeatherController.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialParameterCollection.h"
#include "Net/UnrealNetwork.h"

AFrostfallWeatherController::AFrostfallWeatherController()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.05f;
	bReplicates = true;
	bAlwaysRelevant = true;
}

void AFrostfallWeatherController::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const
{
	Super::GetLifetimeReplicatedProps(Out);
	DOREPLIFETIME(AFrostfallWeatherController, Rain);
	DOREPLIFETIME(AFrostfallWeatherController, Snowfall);
	DOREPLIFETIME(AFrostfallWeatherController, Temperature);
	DOREPLIFETIME(AFrostfallWeatherController, Wind);
}

void AFrostfallWeatherController::Tick(float Dt)
{
	Super::Tick(Dt);
	// wet in ~30 s of heavy rain, dry in ~3 min; puddles fill and drain slower than surfaces
	Wetness = FMath::Clamp(Wetness + Dt * (Rain > 0.f ? Rain / 30.f : -1.f / 180.f), 0.f, 1.f);
	Puddle = FMath::Clamp(Puddle + Dt * (Rain > 0.2f ? Rain / 90.f : -1.f / 360.f), 0.f, 1.f);
	const bool bFreezing = Temperature <= 1.f;
	Snow = FMath::Clamp(Snow + Dt * (bFreezing ? Snowfall / 120.f : -FMath::Max(Temperature, 0.f) / 1500.f), 0.f, 1.f);
	Flash = FMath::Max(0.f, Flash - Dt * 6.f);

	if (!Collection || GetNetMode() == NM_DedicatedServer) { return; }
	const TPair<const TCHAR*, float> Values[] = {
		{TEXT("Wetness"), Wetness}, {TEXT("PuddleLevel"), Puddle}, {TEXT("Snow"), Snow},
		{TEXT("RainIntensity"), Rain}, {TEXT("Temperature"), Temperature}, {TEXT("LightningFlash"), Flash}};
	for (const auto& V : Values) { UKismetMaterialLibrary::SetScalarParameterValue(this, Collection, V.Key, V.Value); }
	UKismetMaterialLibrary::SetVectorParameterValue(this, Collection, TEXT("WindDir"), FLinearColor(Wind.X, Wind.Y, Wind.Z, 0.f));
}
