// Central weather: one actor drives MPC_FF_Weather. Server sets targets, every client simulates. NOT compiled yet.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FrostfallWeatherController.generated.h"

class UMaterialParameterCollection;

UCLASS()
class AFrostfallWeatherController : public AActor
{
	GENERATED_BODY()
public:
	AFrostfallWeatherController();
	virtual void Tick(float DeltaSeconds) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;

	UPROPERTY(EditAnywhere, Category = "Weather") TObjectPtr<UMaterialParameterCollection> Collection;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Replicated, Category = "Weather") float Rain = 0.f;      // 0..1
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Replicated, Category = "Weather") float Snowfall = 0.f;  // 0..1
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Replicated, Category = "Weather") float Temperature = 8.f; // Celsius
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Replicated, Category = "Weather") FVector Wind = FVector(1.f, 0.3f, 0.f);

	UFUNCTION(BlueprintCallable, Category = "Weather") void Lightning() { Flash = 1.f; }
	/** Characters show breath vapour below this. */
	UFUNCTION(BlueprintPure, Category = "Weather") bool IsBreathVisible() const { return Temperature < 4.f; }

private:
	float Wetness = 0.f, Puddle = 0.f, Snow = 0.f, Flash = 0.f;
};
