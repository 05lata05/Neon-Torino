#include "StuntRamps.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogRamps, Log, All);

namespace
{
	const TCHAR* const RampSlot = TEXT("NeonTorinoRamps");
	constexpr float Long = 620.f, Wide = 380.f, Slope = 13.f; // cm, degrees
	constexpr float Enough = 8.f;							  // metres of a good jump
	constexpr int32 FirstPrize = 250;

	struct FRamp
	{
		double East, South; // foot of the board, metres
		float Yaw;			// the way up, degrees from east towards south
	};
	const FRamp Ramps[] = {
		{-588, -718, 45.f}, {-624, 968, 210.f}, {1212, -370, 45.f}, {-36, -472, 285.f},
		{1014, 266, 315.f}, {-876, 1214, 195.f}, {696, 1130, 15.f}, {996, 926, 120.f},
	};
}

AStuntRamps::AStuntRamps()
{
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeFinder(TEXT("/Engine/BasicShapes/Cube.Cube"));
	auto Make = [this](const TCHAR* Name, bool bSolid)
	{
		UInstancedStaticMeshComponent* Part = CreateDefaultSubobject<UInstancedStaticMeshComponent>(Name);
		Part->SetupAttachment(RootComponent);
		Part->SetStaticMesh(CubeFinder.Object);
		Part->SetCollisionProfileName(bSolid ? TEXT("BlockAll") : TEXT("NoCollision"));
		return Part;
	};
	Boards = Make(TEXT("Boards"), true);
	Frames = Make(TEXT("Frames"), true);
	Reds = Make(TEXT("Reds"), false);
	Whites = Make(TEXT("Whites"), false);
}

void AStuntRamps::BeginPlay()
{
	Super::BeginPlay();
	const TPair<UInstancedStaticMeshComponent*, const TCHAR*> Paints[] = {{Boards, TEXT("MI_Plywood_Orange")}, {Frames, TEXT("MI_Paint_Black")}, {Reds, TEXT("MI_Paint_Red")}, {Whites, TEXT("MI_Paint_White")}};
	for (const TPair<UInstancedStaticMeshComponent*, const TCHAR*>& Paint : Paints)
	{
		if (UMaterialInterface* Material = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Art/Materials/%s.%s"), Paint.Value, Paint.Value), nullptr, LOAD_NoWarn | LOAD_Quiet))
		{
			Paint.Key->SetMaterial(0, Material);
		}
	}
	const float Run = Long * FMath::Cos(FMath::DegreesToRadians(Slope)), Rise = Long * FMath::Sin(FMath::DegreesToRadians(Slope));
	for (int32 i = 0; i < GetNum(); ++i)
	{
		const FTransform Foot = GetRamp(i);
		auto Put = [&Foot](UInstancedStaticMeshComponent* Part, const FVector& At, const FVector& Size, float Pitch)
		{
			Part->AddInstance(FTransform(FRotator(Pitch, 0.f, 0.f), At, Size * 0.01f) * Foot, true);
		};
		const FVector Up = FRotator(Slope, 0.f, 0.f).RotateVector(FVector::UpVector), Along = FRotator(Slope, 0.f, 0.f).RotateVector(FVector::ForwardVector);
		Put(Boards, Along * Long * 0.5f - Up * 6.f, FVector(Long, Wide, 12.f), Slope);
		for (int32 Side = -1; Side <= 1; Side += 2)
		{
			const FVector Edge(0.f, Side * (Wide * 0.5f - 6.f), 0.f);
			for (const float T : {0.4f, 0.7f, 0.98f})
			{
				const float High = Rise * T - 10.f;
				Put(Frames, Edge + FVector(Run * T, 0.f, High * 0.5f), FVector(10.f, 10.f, High), 0.f);
			}
			Put(Frames, Edge + FVector(Run * 0.7f, 0.f, 6.f), FVector(Run * 0.6f, 10.f, 8.f), 0.f);
			for (int32 k = 0; k < 10; ++k)
			{
				Put(k % 2 ? Whites : Reds, Along * Long * (k + 0.5f) / 10.f + Up * 0.6f + FVector(0.f, Side * (Wide * 0.5f - 14.f), 0.f), FVector(Long / 10.f, 28.f, 1.6f), Slope);
			}
		}
		for (int32 k = 0; k < 8; ++k) // the back, seen by who comes from the other side
		{
			Put(k % 2 ? Whites : Reds, FVector(Run + 1.f, Wide * ((k + 0.5f) / 8.f - 0.5f), Rise - 22.f), FVector(3.f, Wide / 8.f, 30.f), 0.f);
		}
		Put(Frames, FVector(Run - 6.f, 0.f, Rise * 0.3f), FVector(8.f, Wide - 20.f, 10.f), 0.f);
	}
	const UNeonTorinoRamps* Saved = Cast<UNeonTorinoRamps>(UGameplayStatics::LoadGameFromSlot(RampSlot, 0));
	for (int32 i = 0; i < GetNum(); ++i)
	{
		Done.Add(Saved && Saved->Done.IsValidIndex(i) && Saved->Done[i]);
	}
}

int32 AStuntRamps::GetNum() const
{
	return UE_ARRAY_COUNT(Ramps);
}

int32 AStuntRamps::GetDone() const
{
	int32 Count = 0;
	for (const bool bOne : Done)
	{
		Count += bOne;
	}
	return Count;
}

FTransform AStuntRamps::GetRamp(int32 Index) const
{
	const FRamp& Ramp = Ramps[FMath::Clamp(Index, 0, GetNum() - 1)];
	return FTransform(FRotator(0.f, Ramp.Yaw, 0.f), FVector(Ramp.East * 100.0, Ramp.South * 100.0, 5.0));
}

int32 AStuntRamps::Flown(const FVector& From, float Metres)
{
	for (int32 i = 0; i < GetNum(); ++i)
	{
		const FVector Here = GetRamp(i).InverseTransformPosition(From);
		if (Metres < Enough || Done[i] || Here.X < 100.f || Here.X > Long + 500.f || FMath::Abs(Here.Y) > Wide)
		{
			continue;
		}
		Done[i] = true;
		if (UNeonTorinoRamps* Saved = Cast<UNeonTorinoRamps>(UGameplayStatics::CreateSaveGameObject(UNeonTorinoRamps::StaticClass())))
		{
			Saved->Done = Done;
			UGameplayStatics::SaveGameToSlot(Saved, RampSlot, 0);
		}
		UE_LOG(LogRamps, Log, TEXT("Ramp %d: %.1f m, %d of %d"), i, Metres, GetDone(), GetNum());
		return FirstPrize;
	}
	return 0;
}
