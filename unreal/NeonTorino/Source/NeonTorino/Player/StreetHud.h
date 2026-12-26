// What the player sees over the game in Santa Rita: a round-the-player map with the real streets and tram tracks, the name
// of the street, the delivery under way (Player/DeliverySystem) with time and money, the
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

	TArray<FStreetLine> Lines;
	TArray<FString> Names;
	bool bItalian = false;

	UPROPERTY()
	TObjectPtr<class ADeliverySystem> Deliveries;

	UPROPERTY()
	TObjectPtr<class ACityTraffic> Traffic;

	UPROPERTY()
	TObjectPtr<class ACityWeather> Weather;

	UPROPERTY()
	TObjectPtr<class ACityAudio> Audio;
};
