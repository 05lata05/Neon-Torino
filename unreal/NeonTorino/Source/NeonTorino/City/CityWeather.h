// Time of day and weather of Santa Rita: the sun of Turin, moonlight, night, rain, the haze of the plain, street lamps and
// headlights that light the road. It moves the sun and the fog already in the level and writes Night, Windows, Wet and Rain in
// the material collection MPC_City (unreal/scripts/weather_materials.py), which lights windows and signs and wets the asphalt.
//
// Spawned automatically in the SantaRita level by UTransitSubsystem; it can also be placed by hand to change its settings.
// Keys (NeonTorinoPlayerController): T one hour later, P rain on or off.
//
// Real: latitude of Turin, hence the path of the sun (mid October).
// Invented details: a day lasts 48 minutes; when and how long it rains; how many windows are lit at each hour; the light of
// the lamps and of the headlights; the floodlights on the Santuario; the position of the moon, which stands still; brightness and colour of the night.
// Only the lamps and cars nearest to the camera have a real light, taken from a fixed number of them; the others just shine.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CityWeather.generated.h"

class UDirectionalLightComponent;
class UExponentialHeightFogComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UMaterialParameterCollection;
class UPostProcessComponent;
class USkyAtmosphereComponent;
class USpotLightComponent;

UCLASS()
class ACityWeather : public AActor
{
	GENERATED_BODY()

public:
	ACityWeather();
	virtual void Tick(float DeltaSeconds) override;

	// hour when play starts, 0..24
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Weather")
	float StartHour = 16.75f;

	// real minutes of a whole day; 0: the clock stands still
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Weather")
	float DayMinutes = 48.f;

	// rain comes and goes by itself
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Weather")
	bool bChangingWeather = true;

	// the lights that follow the camera: lower them on a slow PC
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Weather")
	int32 LampLights = 36;

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Weather")
	int32 CarLights = 10;

	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Weather")
	void SetHour(float NewHour);

	// bNow: without the slow change
	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Weather")
	void SetRain(bool bOn, bool bNow = false);

	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Weather")
	float GetHour() const { return Hour; }

	UFUNCTION(BlueprintCallable, Category = "Neon Torino|Weather")
	float GetNight() const { return Night; }

	bool IsRaining() const { return bRain; }
	// the lamp whose foot is here has fallen (City/StreetPhysics): it no longer lights the road
	void PutOutLamp(const FVector& Foot);
	float GetRainAmount() const { return Rain; }
	float GetWet() const { return Wet; }
	float GetOpen() const { return Open; } // 1 under the sky, 0 under a roof (looked at only when it rains)

	// colour that shines, more at night (shop signs); null until import_art.py has made its material
	static UMaterialInterface* Letters(); // for a UTextRenderComponent: shines at night
	static UMaterialInterface* Shining(UObject* Outer, const FLinearColor& Colour);

protected:
	virtual void BeginPlay() override;

private:
	void FindLamps();
	void Sky();
	void PlaceLampLights(const FVector& Eye);
	void PlaceCarLights(const FVector& Eye);
	void Shelter(const FVector& Eye, float Dt);

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UDirectionalLightComponent> Moon;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UPostProcessComponent> Look;

	UPROPERTY()
	TObjectPtr<UDirectionalLightComponent> Sun;

	UPROPERTY()
	TObjectPtr<UExponentialHeightFogComponent> Fog;

	UPROPERTY()
	TObjectPtr<USkyAtmosphereComponent> Air;

	UPROPERTY()
	TObjectPtr<UMaterialParameterCollection> Values;

	UPROPERTY()
	TObjectPtr<UMaterialInstanceDynamic> Drops;

	UPROPERTY()
	TArray<TObjectPtr<USpotLightComponent>> LampPool;

	UPROPERTY()
	TArray<TObjectPtr<USpotLightComponent>> CarPool; // the first two are the player's

	TArray<FVector> Lamps; // the heads of the street lamps
	UPROPERTY()
	TArray<TObjectPtr<USpotLightComponent>> Floods;

	float SunPower = 10.f, FogDensity = 0.02f;
	float Hour = 12.f, Night = 0.f;
	float Rain = 0.f, Wet = 0.f; // 0..1, follow bRain slowly
	bool bRain = false;
	float NextChange = 0.f; // hours to the next change of weather
	float Open = 1.f;       // 1 under the sky, 0 under a roof
	float SunStep = -1.f;   // hour of the last move of the sun
	float LampTimer = 0.f, FindTimer = 0.f;
	int32 Finds = 0;
};
