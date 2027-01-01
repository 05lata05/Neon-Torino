// The city cars, the van, the taxi and the bus of art/ASSETS.md (A6): their meshes, where the wheels go, and the paints. Shared by the traffic
// (CityTraffic) and by the car the player drives (Player/CarSkin).
#pragma once

#include "CoreMinimal.h"

class UMaterialInterface;
class UStaticMesh;

struct FCarModel
{
	const TCHAR* Name;       // SM_Car_…; the body without wheels is <Name>_Body
	float FrontAxle, RearAxle; // cm forward of the pivot
	float HalfTrack;         // cm from the middle to the wheels' centres
	float WheelRadius;       // cm
	float HalfLength;        // cm
};

namespace CarModels
{
	constexpr int32 Police = 3; // SM_Car_Police: same shape as the hatchback
	constexpr int32 Van = 11, Taxi = 12, Bus = 13; // art/tools/build_work_vehicles.py and build_vehicles.py; nobody but the traffic drives the bus
	constexpr int32 Num = 15;   // the garage saves the index: new cars go at the end
	const FCarModel& Get(int32 Index);
	int32 ByName(const FString& Name); // INDEX_NONE if it is not one of them
	// null until unreal/scripts/import_art.py has imported them
	UStaticMesh* LoadBody(int32 Index);
	UStaticMesh* LoadWheel();
	UStaticMesh* LoadGlass(int32 Index); // the see-through panes of the models that have them apart, to hang on the body; null for the others
	TArray<UMaterialInterface*> LoadPaints();
}
