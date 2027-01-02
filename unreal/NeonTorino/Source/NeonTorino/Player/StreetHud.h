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

	// what the parts below share while one frame is drawn: pixels, unless said
	struct FFrame
	{
		const APawn* Pawn = nullptr;
		UFont* Font = nullptr;
		float Scale = 1.f;         // 1 on a screen 1080 pixels high
		float R = 0.f;             // half the side of the map
		FVector2D C;               // the middle of the map on the screen
		FVector2D P;               // the player, cm
		float PixelsPerCm = 0.f;
		float Yaw = 0.f;           // of the view, radians
		FVector2D Ahead, Right;    // of the view
		float Row = 64.f;          // where the next message goes, before Scale

		FVector2D OnMap(const FVector2D& W) const; // from the city (cm) to the map, from its middle
	};

	void FindSystems();
	void DrawMap(FFrame& Frame);    // StreetHudMap.cpp: streets, way, marks, name of the street
	void DrawJob(FFrame& Frame);    // StreetHudMessages.cpp: money and the job
	void DrawPlaces(FFrame& Frame); // StreetHudMessages.cpp: what one can do here
	void DrawGains(FFrame& Frame);  // StreetHudMessages.cpp: money that comes and goes
	void DrawPlayer(FFrame& Frame); // StreetHudPlayer.cpp: speed, health, weapon
	void DrawPolice(FFrame& Frame); // StreetHudPlayer.cpp: wanted level, fine
	void DrawClock(FFrame& Frame);  // StreetHud.cpp: date, time, radio, keys

	void Write(const FString& Words, FLinearColor Colour, float X, float Y, UFont* Font, float Size);
	void WriteLine(FFrame& Frame, const FString& Text, const FLinearColor& Colour); // the next message, top left

	TArray<FStreetLine> Lines;
	// the lines by the squares of LineCell their box touches, and those that can be on the map now, in the order of Lines: so that
	// drawing costs the same however large the city
	static constexpr double LineCell = 20000.0; // cm
	TMap<FIntPoint, TArray<int32>> LineCells;
	TArray<int32> NearLines;
	FVector2D NearAt = FVector2D::ZeroVector; // where the player was when they were chosen
	double NearReach = 0.0;                   // cm, 0: not chosen yet
	void FileLines();
	void FindNearLines(const FVector2D& P);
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
