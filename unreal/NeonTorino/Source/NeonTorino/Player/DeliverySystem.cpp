#include "DeliverySystem.h"

#include "City/SantaRitaData.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogDeliveries, Log, All);

namespace
{
	const TCHAR* const SaveSlot = TEXT("NeonTorino");
	constexpr float ResultSeconds = 5.f;
}

ADeliverySystem::ADeliverySystem()
{
	PrimaryActorTick.bCanEverTick = true;
	Beam = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Beam"));
	RootComponent = Beam;
	Beam->SetMobility(EComponentMobility::Movable);
	Beam->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Beam->SetCastShadow(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderFinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	Beam->SetStaticMesh(CylinderFinder.Object);
}

void ADeliverySystem::BeginPlay()
{
	Super::BeginPlay();
	Random.Initialize(FMath::Rand());
	Beam->SetVisibility(false, false);
	if (UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial")))
	{
		UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Base, this);
		M->SetVectorParameterValue(TEXT("Color"), FLinearColor(1.f, 0.75f, 0.05f));
		Beam->SetMaterial(0, M);
	}
	if (const UNeonTorinoSave* Saved = Cast<UNeonTorinoSave>(UGameplayStatics::LoadGameFromSlot(SaveSlot, 0)))
	{
		Money = Saved->Money;
		Deliveries = Saved->Deliveries;
	}

	// the middle of every named stretch of street at least 40 m long
	FSantaRitaData Data;
	if (!Data.Load(GetWorld()))
	{
		SetActorTickEnabled(false);
		return;
	}
	TArray<FVector2D> Nodes;
	for (const TSharedPtr<FJsonValue>& N : Data.Array(TEXT("roadGraph"), TEXT("nodes")))
	{
		double E = 0, S = 0;
		FSantaRitaData::ReadPoint(N, E, S);
		const FVector W = Data.ToWorld(E, S);
		Nodes.Add(FVector2D(W.X, W.Y));
	}
	const TArray<TSharedPtr<FJsonValue>>& Streets = Data.Array(TEXT("roadGraph"), TEXT("streets"));
	for (const TSharedPtr<FJsonValue>& V : Data.Array(TEXT("roadGraph"), TEXT("edges")))
	{
		const TArray<TSharedPtr<FJsonValue>>& E = V->AsArray();
		if (E.Num() < 3)
		{
			continue;
		}
		const int32 A = int32(E[0]->AsNumber()), B = int32(E[1]->AsNumber()), Index = int32(E[2]->AsNumber());
		if (!Nodes.IsValidIndex(A) || !Nodes.IsValidIndex(B) || !Streets.IsValidIndex(Index) || FVector2D::Distance(Nodes[A], Nodes[B]) < 4000.0)
		{
			continue;
		}
		FPlace Place;
		Place.P = (Nodes[A] + Nodes[B]) / 2;
		const TSharedPtr<FJsonObject> Object = Streets[Index]->AsObject();
		if (Object.IsValid() && Object->TryGetStringField(TEXT("name"), Place.Street) && !Place.Street.IsEmpty())
		{
			Places.Add(Place);
		}
	}
	UE_LOG(LogDeliveries, Log, TEXT("Deliveries: %d places, %d euros in the pocket"), Places.Num(), Money);
}

bool ADeliverySystem::Choose(const FVector2D& P, double Min, double Max)
{
	for (int32 Try = 0; Try < 200 && !Places.IsEmpty(); ++Try)
	{
		const FPlace& Place = Places[Random.RandRange(0, Places.Num() - 1)];
		const double D = FVector2D::Distance(Place.P, P);
		if (D > Min && D < Max && Place.Street != Street)
		{
			Marker = Place.P;
			Street = Place.Street;
			bMarker = true;
			// a tall thin beam (the basic cylinder is 1 m wide and tall), seen over the parked cars
			SetActorLocation(FVector(Marker.X, Marker.Y, 600.f));
			SetActorScale3D(FVector(0.9f, 0.9f, 12.f));
			Beam->SetVisibility(true, false);
			return true;
		}
	}
	return false;
}

void ADeliverySystem::Pay(int32 Euros)
{
	Money = FMath::Max(0, Money - Euros);
	Save();
}

void ADeliverySystem::Save() const
{
	if (UNeonTorinoSave* Saved = Cast<UNeonTorinoSave>(UGameplayStatics::CreateSaveGameObject(UNeonTorinoSave::StaticClass())))
	{
		Saved->Money = Money;
		Saved->Deliveries = Deliveries;
		UGameplayStatics::SaveGameToSlot(Saved, SaveSlot, 0);
	}
}

void ADeliverySystem::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = Controller ? Controller->GetPawn() : nullptr;
	if (!Pawn)
	{
		return;
	}
	const FVector At = Pawn->GetActorLocation();
	const FVector2D P(At.X, At.Y);
	ResultTime = FMath::Max(0.f, ResultTime - DeltaSeconds);

	if (!bMarker)
	{
		Pause -= DeltaSeconds;
		if (Pause <= 0.f && !Choose(P, 8000.0, 30000.0))
		{
			Pause = 5.f; // nothing near: look again later
		}
		return;
	}
	const double Distance = FVector2D::Distance(P, Marker);
	if (!bUnderWay)
	{
		if (Distance < MarkerRadius)
		{
			// picked up: where to
			if (Choose(P, 40000.0, 110000.0))
			{
				const float Metres = float(FVector2D::Distance(P, Marker)) / 100.f;
				Reward = FMath::RoundToInt((RewardBase + RewardPerMetre * Metres) / 5.f) * 5;
				TimeLeft = Metres / ExpectedSpeed + TimeMargin;
				bUnderWay = true;
			}
		}
		else if (Distance > 60000.0)
		{
			bMarker = false; // left behind: another one nearer
			Beam->SetVisibility(false, false);
			Pause = 1.f;
		}
		return;
	}
	TimeLeft -= DeltaSeconds;
	const bool bArrived = Distance < MarkerRadius;
	if (bArrived || TimeLeft <= 0.f)
	{
		LastResult = bArrived ? 1 : -1;
		ResultTime = ResultSeconds;
		if (bArrived)
		{
			Money += Reward;
			++Deliveries;
			Save();
		}
		bUnderWay = false;
		bMarker = false;
		Beam->SetVisibility(false, false);
		Pause = 6.f;
	}
}
