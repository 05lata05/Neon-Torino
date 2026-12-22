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

UStaticMesh* CarModels::LoadWheel()
{
	return LoadArt<UStaticMesh>(TEXT("Vehicles"), TEXT("SM_Car_Wheel"));
}

TArray<UMaterialInterface*> CarModels::LoadPaints()
{
	TArray<UMaterialInterface*> Out;
	for (const TCHAR* Name : {TEXT("MI_Paint_White"), TEXT("MI_Paint_Silver"), TEXT("MI_Paint_Black"), TEXT("MI_Paint_Blue"), TEXT("MI_Paint_Red"), TEXT("MI_Paint_Teal")})
	{
		if (UMaterialInterface* Paint = LoadArt<UMaterialInterface>(TEXT("Materials"), Name))
		{
			Out.Add(Paint);
		}
	}
	return Out;
}
