#include "CarGarage.h"

#include "CarHandling.h"
#include "CarSkin.h"
#include "City/SantaRitaData.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "LightRing.h"
#include "NeonTorinoPawn.h"
#include "Transit/CarModels.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogGarage, Log, All);

namespace
{
	const TCHAR* const GarageSlot = TEXT("NeonTorinoGarage");
	constexpr double GarageEast = 110, GarageSouth = -90; // metres: the nearest stretch of street is used
}

ACarGarage::ACarGarage()
{
	PrimaryActorTick.bCanEverTick = true;
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeFinder(TEXT("/Engine/BasicShapes/Cube.Cube"));
	Ring = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Ring"));
	RootComponent = Ring;
	Ring->SetMobility(EComponentMobility::Movable);
	Ring->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Ring->SetCastShadow(false);
	Ring->SetStaticMesh(CubeFinder.Object);
	Ring->SetVisibility(false);
}

void ACarGarage::BeginPlay()
{
	Super::BeginPlay();
	FSantaRitaData Data;
	FString Street;
	if (!Data.Load(GetWorld()) || !Data.StreetNear(GarageEast, GarageSouth, 35.0, Place, Yaw, Street))
	{
		SetActorTickEnabled(false);
		return;
	}
	SetActorLocation(FVector(Place.X, Place.Y, 12.f));
	LightRing::Build(*Ring, Radius * 0.8f);
	Ring->SetMaterial(0, LightRing::Light(this, Colour(), 0.f));
	Ring->SetVisibility(true);
	if (const UNeonTorinoGarage* Saved = Cast<UNeonTorinoGarage>(UGameplayStatics::LoadGameFromSlot(GarageSlot, 0)))
	{
		Cars = Saved->Cars;
	}
	UE_LOG(LogGarage, Log, TEXT("Garage in %s, %d cars"), *Street, Cars.Num());
}

FString ACarGarage::NameOf(const FGarageCar& Car, bool bItalian)
{
	static const TCHAR* const Names[CarModels::Num][2] = {{TEXT("Berlina"), TEXT("Hatchback")}, {TEXT("Utilitaria"), TEXT("City car")}, {TEXT("SUV"), TEXT("SUV")}, {TEXT("Volante"), TEXT("Police car")}};
	const FString Name = Car.Model >= 0 && Car.Model < CarModels::Num ? Names[Car.Model][bItalian ? 0 : 1] : (bItalian ? TEXT("Sportiva") : TEXT("Sports car"));
	return Car.Health < 99.5f ? FString::Printf(TEXT("%s (%d%%)"), *Name, FMath::RoundToInt(Car.Health)) : Name;
}

void ACarGarage::PutAway(const ANeonTorinoPawn& Car)
{
	FGarageCar One;
	if (const UCarSkin* Skin = Car.FindComponentByClass<UCarSkin>())
	{
		One.Model = Skin->GetModel();
		One.Paint = Skin->GetPaint();
	}
	if (const UCarHandling* Handling = Car.GetHandling())
	{
		One.Health = Handling->GetHealth();
	}
	Cars.Add(One);
	Save();
	UE_LOG(LogGarage, Log, TEXT("Put away: %s, %s"), *NameOf(One, false), *One.Paint);
}

FTransform ACarGarage::GetWayOut() const
{
	return FTransform(FRotator(0.f, Yaw, 0.f), FVector(Place.X, Place.Y, 5.f));
}

void ACarGarage::TakenOut(int32 Index)
{
	if (Cars.IsValidIndex(Index))
	{
		UE_LOG(LogGarage, Log, TEXT("Taken out: %s"), *NameOf(Cars[Index], false));
		Cars.RemoveAt(Index);
		Save();
	}
}

void ACarGarage::Save() const
{
	if (UNeonTorinoGarage* Saved = Cast<UNeonTorinoGarage>(UGameplayStatics::CreateSaveGameObject(UNeonTorinoGarage::StaticClass())))
	{
		Saved->Cars = Cars;
		UGameplayStatics::SaveGameToSlot(Saved, GarageSlot, 0);
	}
}

void ACarGarage::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = Controller ? Controller->GetPawn() : nullptr;
	bHere = Pawn && FVector2D::Distance(FVector2D(Pawn->GetActorLocation()), Place) < Radius;
}
