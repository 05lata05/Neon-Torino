// The city cars of art/ASSETS.md (A6): their meshes, where the wheels go, and the paints. Shared by the traffic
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
	constexpr int32 NumCity = 3; // the ones of the traffic
	constexpr int32 Police = 3;  // SM_Car_Police: same shape as the hatchback
	constexpr int32 Num = 4;
	const FCarModel& Get(int32 Index);
	int32 ByName(const FString& Name); // INDEX_NONE if it is not one of them
	// null until unreal/scripts/import_art.py has imported them
	UStaticMesh* LoadBody(int32 Index);
	UStaticMesh* LoadWheel();
	TArray<UMaterialInterface*> LoadPaints();
}
