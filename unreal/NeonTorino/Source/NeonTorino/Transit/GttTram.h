// A GTT tram of the Hitachi series 8000 (design Giugiaro), the trams of lines 4 and 10: five articulated modules
// following its line along the rails, stopping at the stops and braking for whatever is on the track ahead.
//
// Real data (GTT, Hitachi Rail, tramditorino.it): 28 m long, 2.40 m wide, 3.48 m tall; five modules on three
// bogies, cab modules and the middle one on bogies, the two suspended modules carry the doors; single-ended
// (one cab, doors on the right only); four double doors of 1.30 m; yellow and blue livery (the city's colours).
// Invented details: module lengths (7 + 4.4 + 5.6 + 4.4 + 6.2 m, with 10 cm bellows), the exact layout of the livery, the cab shape
// and all the parts are simple boxes until a Blender model exists; colours can be changed in the Details panel.
//
// The driving rules are ported from the browser game (src/entities/trams.js): stop when the next stop is less
// than about a metre away, wait, then go; slow down on a square-root curve before stops and obstacles; brake
// harder when something is very close; at the end of the line start again from its beginning. The browser
// game's numbers were tuned for its smaller scale; here they are real-world values: 50 km/h top speed,
// 1.2 m/s² acceleration, 1.5 m/s² service and 3 m/s² emergency braking, 10–15 s at each stop.
//
// Mesh slots (art/ASSETS.md, GTT tram A3): one slot per module (SM_GTT8000_Module0…4) and one for the door leaf
// (SM_GTT8000_DoorLeaf). An empty slot is filled in Setup with the asset of the same name imported by
// unreal/scripts/import_art.py anywhere under /Game/Art; if that is missing too, the placeholder boxes above are
// drawn. A module model replaces that module's boxes (the hidden box keeps the collision, so the other trams' and
// the cars' collisions do not depend on the art), placed by its contract pivot: centre of the module at rail-top
// height, front (+X) towards the cab. The eight door leaves (two per double door) are always separate parts, the
// model's or 0.65 × 2.1 m boxes, and open at the stops once the tram has stopped; the tram leaves only with
// the doors closed.
// Invented details: the door motion (out by 6 cm, then sliding 0.65 m along the body away from the door's centre,
// about like the real swing-plug doors, 3 s each way), the doors closing in the last 3 s of the stop, and the way the
// leaf model lies (art/ASSETS.md): outer face at its front (+X), the leaf going from its hinge pivot towards Unreal
// −Y (Blender +X); bFlipDoorLeafModel mirrors it if a model is the other way round.
//
// With the models that have an inside (art/tools/build_tram_inside.py) the player can ride: E at the open doors, 2 euros (invented), a walk
// along the aisle through the bellows, E again at a stop. The passengers, invented too, sit there only while the player is near.
#pragma once

#include "City/WalkingBody.h"
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GttTram.generated.h"

class AOnFootPlayer;
class UPointLightComponent;
class USplineComponent;
class UStaticMesh;
class UStaticMeshComponent;

UCLASS()
class AGttTram : public AActor
{
	GENERATED_BODY()

public:
	AGttTram();

	// path: the line's track; stops: distances along it (cm) and their names; start: distance of the tram's front (cm)
	void Setup(USplineComponent* InPath, const TArray<float>& InStops, const TArray<FString>& InNames, const FString& InLine, float Start);

	virtual void Tick(float DeltaSeconds) override;

	// the player in and out of the open doors (Transit/TramNetwork); only once the models with their inside are imported
	FVector FindOpenDoor(const FVector& Near) const; // where one stands to get on; zero: the doors are shut
	bool OpenDoor(const FVector& Near, FVector& At, FVector& In) const; // for the passers-by: not when they are about to close
	bool Comes(const FVector2D& Zebra, float Half) const; // it is on it, or will be in a few seconds
	bool Board(AOnFootPlayer* Person);
	bool Alight(AOnFootPlayer* Person);
	FString GetWords(const AOnFootPlayer& Person, bool bItalian) const;

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Tram")
	float TopSpeed = 1390.f; // cm/s, 50 km/h

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Tram")
	float Acceleration = 120.f; // cm/s²

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Tram")
	float ServiceBraking = 150.f; // cm/s²

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Tram")
	float EmergencyBraking = 300.f; // cm/s²

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Tram")
	float LookAhead = 3400.f; // cm: how far ahead the driver looks for obstacles

	// livery (approximate, see the header comment)
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Tram")
	FLinearColor Yellow = FLinearColor(0.95f, 0.70f, 0.02f);

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Tram")
	FLinearColor Blue = FLinearColor(0.02f, 0.10f, 0.40f);

	UPROPERTY(VisibleAnywhere, Category = "Neon Torino|Tram")
	FString Line;

	static constexpr int32 NumModules = 5;

	// SM_GTT8000_Module0 (cab) … Module4 (rear): pivot at the centre of the module at rail-top height, front +X
	UPROPERTY(EditAnywhere, EditFixedSize, Category = "Neon Torino|Tram|Meshes")
	TArray<TObjectPtr<UStaticMesh>> ModuleMeshes;

	// SM_GTT8000_DoorLeaf: one leaf, 0.65 × 2.1 m, pivot at its hinge side (see the header comment)
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Tram|Meshes")
	TObjectPtr<UStaticMesh> DoorLeafMesh;

	// mirrors the door leaf model if it extends from its hinge the other way
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Tram|Meshes")
	bool bFlipDoorLeafModel = false;

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Tram")
	float DoorTime = 3.f; // seconds to open or close the doors

private:
	UPROPERTY(VisibleAnywhere)
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere)
	TArray<TObjectPtr<UStaticMeshComponent>> Modules;

	// two leaves per double door, rear leaf first; FDoorLeaf of the same index says where it hinges
	UPROPERTY(VisibleAnywhere)
	TArray<TObjectPtr<UStaticMeshComponent>> DoorLeaves;

	struct FDoorLeaf
	{
		int32 Module = 0;
		FVector Hinge = FVector::ZeroVector; // cm from the module's centre: x forward, y right (outside), z up
		float Extent = 1.f;                  // +1 the closed leaf extends forward from the hinge, -1 backwards
	};
	TArray<FDoorLeaf> LeafLayout;

	UPROPERTY()
	TObjectPtr<USplineComponent> Path;

	// of the models of the modules, in their order; empty while the boxes are in use
	UPROPERTY()
	TArray<TObjectPtr<UStaticMeshComponent>> Models;

	// who sits inside and the lamps, there only while the player is near: the driver first
	UPROPERTY()
	TArray<TObjectPtr<USceneComponent>> Seats;
	UPROPERTY()
	TArray<FWalkingBody> Aboard;
	UPROPERTY()
	TArray<TObjectPtr<UPointLightComponent>> Lamps;
	void Inhabit();
	void Empty();

	TWeakObjectPtr<AOnFootPlayer> Rider;
	int32 RiderIn = 0; // the module the player is in
	void CarryRider();
	void Stand(AOnFootPlayer& Person, int32 Module, float X);
	FString StopName() const; // the one it is at, or the next one

	TArray<float> Stops;
	TArray<FString> Names;
	float S = 0.f;          // distance of the front along the path (cm)
	float Speed = 0.f;      // cm/s
	float Dwell = 0.f;      // seconds left at the current stop
	float LastStop = -1e9f; // distance of the last stop served
	float DoorOpen = 0.f;   // 0 closed … 1 open
	bool bDoorLeafModel = false;
	bool bHasInside = false; // the models have see-through panes

	static constexpr float Gap = 10.f;          // cm between modules (bellows)
	static constexpr float Width = 240.f;
	static constexpr float Height = 348.f;
	static constexpr float FloorHeight = 0.f;   // the boxes start at the rail top: low-floor tram
	static constexpr float LeafWidth = 65.f;    // cm, half of a 1.30 m double door
	static constexpr float LeafHeight = 210.f;
	static constexpr float LeafBottom = 5.f;    // cm above the rail top
	static constexpr float PlugOut = 6.f;       // cm the leaves move out before sliding
	static float ModuleLength(int32 Index);     // cm
	static float TotalLength();

	float ObstacleDistance() const;
	// fills the empty slots with the art imported under /Game/Art and swaps the boxes for it
	void FindArtMeshes();
	void ApplyArtMeshes();
	FVector ModuleSizeCm(int32 Index) const;
	void UpdateDoors(float DeltaSeconds);
	void Place();
	void PlaceModule(UStaticMeshComponent* Module, float FrontDistance, float Length);
};
