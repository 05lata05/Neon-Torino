#include "CarModels.h"

#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"

namespace
{
	const FCarModel AllCars[CarModels::Num] = {
		{TEXT("SM_Car_Hatchback"), 124.f, -124.f, 72.5f, 30.f, 198.f},
		{TEXT("SM_Car_City_Tall"), 117.f, -115.f, 68.5f, 29.f, 183.f},
		{TEXT("SM_Car_SUV"), 132.f, -130.f, 79.f, 33.5f, 210.f},
		{TEXT("SM_Car_Police"), 124.f, -124.f, 72.5f, 30.f, 198.f},
		// art/tools/build_cars_turin.py
		{TEXT("SM_Car_City_Square"), 107.3f, -122.7f, 70.65f, 30.5f, 184.3f},
		{TEXT("SM_Car_Retro"), 107.55f, -122.45f, 69.85f, 29.3f, 178.55f},
		{TEXT("SM_Car_Chic"), 115.1f, -123.9f, 72.3f, 29.3f, 192.1f},
		{TEXT("SM_Car_Supermini"), 122.5f, -137.9f, 76.15f, 31.1f, 204.4f},
		{TEXT("SM_Car_Crossover"), 121.5f, -134.2f, 77.3f, 34.5f, 204.2f},
		{TEXT("SM_Car_Offroad"), 132.15f, -133.65f, 78.7f, 34.5f, 217.15f},
		{TEXT("SM_Car_Old_4x4"), 107.f, -109.f, 61.5f, 28.5f, 169.f},
		// art/tools/build_work_vehicles.py
		{TEXT("SM_Car_Van"), 175.85f, -169.15f, 91.f, 34.3f, 270.65f},
		{TEXT("SM_Car_Taxi"), 122.5f, -137.9f, 76.15f, 31.1f, 204.4f},
		// art/tools/build_bus.py
		{TEXT("SM_GTT_Bus"), 295.f, -305.f, 110.5f, 48.f, 600.f},
		// art/tools/build_car_sport.py
		{TEXT("SM_Car_Sport"), 131.5f, -130.5f, 82.5f, 33.5f, 217.5f},
	};

	template <class T>
	T* LoadArt(const TCHAR* Folder, const FString& Name)
	{
		return LoadObject<T>(nullptr, *(FString(TEXT("/Game/Art/")) + Folder + TEXT("/") + Name + TEXT(".") + Name));
	}
}

const FCarModel& CarModels::Get(int32 Index)
{
	return AllCars[FMath::Clamp(Index, 0, Num - 1)];
}

int32 CarModels::ByName(const FString& Name)
{
	for (int32 i = 0; i < Num; ++i)
	{
		if (Name == AllCars[i].Name)
		{
			return i;
		}
	}
	return INDEX_NONE;
}

UStaticMesh* CarModels::LoadBody(int32 Index)
{
	return LoadArt<UStaticMesh>(TEXT("Vehicles"), FString(Get(Index).Name) + TEXT("_Body"));
}

UStaticMesh* CarModels::LoadGlass(int32 Index)
{
	return Index >= Bus && Index < Num ? LoadArt<UStaticMesh>(TEXT("Vehicles"), FString(Get(Index).Name) + TEXT("_Glass")) : nullptr;
}

UStaticMesh* CarModels::LoadWheel()
{
	return LoadArt<UStaticMesh>(TEXT("Vehicles"), TEXT("SM_Car_Wheel"));
}

TArray<UMaterialInterface*> CarModels::LoadPaints()
{
	TArray<UMaterialInterface*> Out;
	for (const TCHAR* Name : {TEXT("MI_Paint_White"), TEXT("MI_Paint_Silver"), TEXT("MI_Paint_Black"), TEXT("MI_Paint_Blue"), TEXT("MI_Paint_Red"), TEXT("MI_Paint_Teal"), TEXT("MI_Paint_Maroon")})
	{
		UMaterialInterface* Paint = LoadArt<UMaterialInterface>(TEXT("Materials"), FString(Name) + TEXT("_Car")); // varnished (import_art.py)
		if (!Paint)
		{
			Paint = LoadArt<UMaterialInterface>(TEXT("Materials"), Name);
		}
		if (Paint)
		{
			Out.Add(Paint);
		}
	}
	return Out;
}
