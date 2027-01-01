// What fills the streets: parked cars, rows of trees, zebra crossings, lane lines, blue parking lines, traffic lights, toret fountains, waste
// containers, railings and bollards, from unreal/import/santa_rita_scatter.json (tools/street_scene.py, which holds
// the rules and says what is real and what is invented).
//
// Spawned automatically in the SantaRita level by UTransitSubsystem; it can also be placed by hand.
//
// The file lists, for every model of art/ASSETS.md, positions in metres [east, south] and the direction of its front
// in degrees from east towards south, and for the trees a scale. A key "SM_Car_SUV|Paint_Red" puts the material MI_Paint_Red on the first slot.
// Models and materials are the ones imported by unreal/scripts/import_art.py under /Game/Art; a model that is not
// there is skipped (no placeholders: the streets are simply emptier).
// Santa Rita is flat: everything stands at the heights of tools/export_gltf.mjs (roads 8 cm, sidewalks 5 cm).
// Invented details here: the distances beyond which things are not drawn, how many lamps of rooms shine at once.
// The models are static, like the city: cars and people hit them, the trams' look-ahead ignores them.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SantaRitaData.h"
#include "StreetScene.generated.h"

class UHierarchicalInstancedStaticMeshComponent;
class UMaterialInterface;
class UPointLightComponent;
class UStaticMesh;

UCLASS()
class AStreetScene : public AActor
{
	GENERATED_BODY()

public:
	AStreetScene();

	// the layout (relative to the project folder)
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Street scene")
	FString ScatterFile = TEXT("../import/santa_rita_scatter.json");

	// the gameplay data, only used to find the axis mapping (see SantaRitaData.h)
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Street scene")
	FString DataFile = TEXT("../import/santa_rita_data.json");

	// -1: automatic (see SantaRitaData.h); 0..7: forced
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Street scene")
	int32 AxisMode = -1;

	// share of the parked cars that is drawn: lower it on a slow PC
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Street scene", meta = (ClampMin = "0", ClampMax = "1"))
	float ParkedCars = 1.f;

	// not drawn beyond these distances (cm, 0: always drawn)
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Street scene")
	float CarCullDistance = 30000.f;

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Street scene")
	float PropCullDistance = 20000.f;

	// furniture of the rooms (SM_Room_*): seen from inside or through a window
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Street scene")
	float RoomCullDistance = 5000.f;

	UPROPERTY(EditAnywhere, Category = "Neon Torino|Street scene")
	float TreeCullDistance = 80000.f;

	// lamps of garages and entrance halls
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Street scene")
	float LampCullDistance = 9000.f;

	// lamps of single rooms: only the nearest ones shine, from a fixed number of lights
	UPROPERTY(EditAnywhere, Category = "Neon Torino|Street scene")
	float RoomLampDistance = 3500.f;

	virtual void Tick(float DeltaSeconds) override;

	// the player steals the nearest parked car within Reach (cm): it disappears, the caller puts a vehicle in its place
	bool TakeCar(const FVector& At, float Reach, FTransform& OutPlace, FString& OutModel, UMaterialInterface*& OutPaint);

protected:
	virtual void BeginPlay() override;

private:
	UPROPERTY(VisibleAnywhere)
	TObjectPtr<USceneComponent> Root;

	struct FRoomLamp
	{
		FVector At;
		float Candelas = 0.f, Reach = 0.f;
	};
	TArray<FRoomLamp> RoomLamps;

	UPROPERTY()
	TArray<TObjectPtr<UPointLightComponent>> RoomLights;
	TArray<int32> RoomLit; // the lamp each of them stands for, or INDEX_NONE
	UPROPERTY()
	TObjectPtr<class ACityWeather> Weather;

	UPointLightComponent* MakeLamp();

	FSantaRitaData Data;
	TMap<UHierarchicalInstancedStaticMeshComponent*, FString> CarComponents; // parked cars: component -> model name

	// the models and materials imported under /Game/Art, by asset name
	static void ListArt(UClass* Class, TMap<FName, FSoftObjectPath>& Out);
	UHierarchicalInstancedStaticMeshComponent* MakeInstances(UStaticMesh* Mesh, bool bCollision, float CullDistance);
};
