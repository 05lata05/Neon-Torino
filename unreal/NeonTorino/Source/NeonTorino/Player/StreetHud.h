// What the player sees over the game in Santa Rita: a round-the-player map with the real streets and tram tracks, the name
// of the street, the jobs (Player/DeliverySystem) with the way to them, time and money, the damage of the car, the
// time of day (City/CityWeather), the wanted level, and what the E key would do. Drawn with the canvas: no widgets to make in the editor.
// Text in Italian or English, following the language of the system; street names are always the real Italian ones.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "StreetHud.generated.h"

UCLASS()
class AStreetHud : public AHUD
{
	GENERATED_BODY()

public:
	virtual void DrawHUD() override;

	// metres from the player to the edge of the map
	UPROPERTY(EditAnywhere, Category = "Neon Torino|HUD")
	float MapRadius = 180.f;

protected:
	virtual void BeginPlay() override;

private:
	struct FStreetLine
	{
		FVector2D A, B; // cm
		int32 Street = INDEX_NONE; // index in Names, INDEX_NONE for a tram track
		float Width = 1.f;
	};

	void Write(const FString& Words, FLinearColor Colour, float X, float Y, UFont* Font, float Size);

	TArray<FStreetLine> Lines;
	TArray<FString> Names;
	bool bItalian = false;

	UPROPERTY()
	TObjectPtr<class ADeliverySystem> Deliveries;

	UPROPERTY()
	TObjectPtr<class APropertySystem> Properties;

	UPROPERTY()
	TObjectPtr<class ARacket> Racket;

	UPROPERTY()
	TObjectPtr<class APoliceHelicopter> Helicopter;

	UPROPERTY()
	TObjectPtr<class ACarGarage> Garage;

	UPROPERTY()
	TObjectPtr<class AWeaponry> Weapons;

	UPROPERTY()
	TObjectPtr<class ACityActivities> Activities;

	UPROPERTY()
	TObjectPtr<class ACityTraffic> Traffic;

	UPROPERTY()
	TObjectPtr<class ACityWeather> Weather;

	UPROPERTY()
	TObjectPtr<class ACityAudio> Audio;
};
