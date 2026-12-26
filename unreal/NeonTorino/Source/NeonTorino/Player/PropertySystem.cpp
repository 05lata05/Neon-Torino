#include "PropertySystem.h"

#include "City/SantaRitaData.h"
#include "Components/StaticMeshComponent.h"
#include "DeliverySystem.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogProperties, Log, All);

namespace
{
	const TCHAR* const PropertySlot = TEXT("NeonTorinoProperties");
	constexpr float SaySeconds = 4.f;

	struct FKind
	{
		const TCHAR* Italian;
		const TCHAR* English;
		double East, South; // roughly here: the nearest stretch of street is used
		int32 Price;
	};
	const FKind Kinds[] = {
		{TEXT("Chiosco del Toret"), TEXT("Toret kiosk"), -90, 130, 400},
		{TEXT("Lavaggio Nebbia"), TEXT("Nebbia car wash"), -480, 420, 900},
		{TEXT("Gelateria Gianduia Blu"), TEXT("Blue Gianduia ice cream"), 240, 180, 1500},
		{TEXT("Officina Bulloni"), TEXT("Bulloni workshop"), -260, -330, 2500},
		{TEXT("Radio Neon 011"), TEXT("Radio Neon 011"), -700, 760, 4000},
		{TEXT("Palestra Ferro Vecchio"), TEXT("Old Iron gym"), 420, 960, 6000},
		{TEXT("Cinema Portici"), TEXT("Portici cinema"), 330, -260, 9000},
		{TEXT("Taxi Mole Notte"), TEXT("Mole Night taxis"), -820, -120, 14000},
	};
}

APropertySystem::APropertySystem()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderFinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	for (int32 i = 0; i < UE_ARRAY_COUNT(Kinds); ++i)
	{
		UStaticMeshComponent* Disc = CreateDefaultSubobject<UStaticMeshComponent>(*FString::Printf(TEXT("Disc%d"), i));
		Disc->SetupAttachment(Root);
		Disc->SetMobility(EComponentMobility::Movable);
		Disc->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Disc->SetCastShadow(false);
		Disc->SetStaticMesh(CylinderFinder.Object);
		Disc->SetVisibility(false);
		Discs.Add(Disc);
	}
}

void APropertySystem::BeginPlay()
{
	Super::BeginPlay();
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
	UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	const UNeonTorinoProperties* Saved = Cast<UNeonTorinoProperties>(UGameplayStatics::LoadGameFromSlot(PropertySlot, 0));
	for (int32 i = 0; i < UE_ARRAY_COUNT(Kinds); ++i)
	{
		const FKind& Kind = Kinds[i];
		const FVector W = Data.ToWorld(Kind.East, Kind.South);
		FBusiness One;
		One.Italian = Kind.Italian;
		One.English = Kind.English;
		One.Price = Kind.Price;
		double Least = TNumericLimits<double>::Max();
		for (const TSharedPtr<FJsonValue>& V : Data.Array(TEXT("roadGraph"), TEXT("edges")))
		{
			const TArray<TSharedPtr<FJsonValue>>& E = V->AsArray();
			const int32 A = E.Num() < 3 ? INDEX_NONE : int32(E[0]->AsNumber()), B = E.Num() < 3 ? INDEX_NONE : int32(E[1]->AsNumber()), Index = E.Num() < 3 ? INDEX_NONE : int32(E[2]->AsNumber());
			if (!Nodes.IsValidIndex(A) || !Nodes.IsValidIndex(B) || !Streets.IsValidIndex(Index) || FVector2D::Distance(Nodes[A], Nodes[B]) < 3500.0)
			{
				continue;
			}
			const FVector2D Middle = (Nodes[A] + Nodes[B]) / 2;
			const double D = FVector2D::Distance(Middle, FVector2D(W.X, W.Y));
			FString Name;
			const TSharedPtr<FJsonObject> Object = Streets[Index]->AsObject();
			if (D < Least && Object.IsValid() && Object->TryGetStringField(TEXT("name"), Name) && !Name.IsEmpty())
			{
				Least = D;
				One.P = Middle;
				One.Street = Name;
			}
		}
		One.bMine = Saved && Saved->Owned.Contains(i);
		One.Till = Saved && Saved->Till.IsValidIndex(i) ? Saved->Till[i] : 0.f;
		All.Add(One);
		Discs[i]->SetWorldLocation(FVector(One.P.X, One.P.Y, 12.f));
		Discs[i]->SetWorldScale3D(FVector(Radius * 0.012f, Radius * 0.012f, 0.04f));
		Discs[i]->SetVisibility(true);
		if (Base)
		{
			Discs[i]->SetMaterial(0, UMaterialInstanceDynamic::Create(Base, this));
		}
		Paint(i);
		UE_LOG(LogProperties, Log, TEXT("%s in %s: %d euros%s"), One.English, *One.Street, One.Price, One.bMine ? TEXT(", mine") : TEXT(""));
	}
}

void APropertySystem::EndPlay(const EEndPlayReason::Type Reason)
{
	Save();
	Super::EndPlay(Reason);
}

void APropertySystem::Paint(int32 Index)
{
	if (UMaterialInstanceDynamic* M = Cast<UMaterialInstanceDynamic>(Discs[Index]->GetMaterial(0)))
	{
		M->SetVectorParameterValue(TEXT("Color"), All[Index].bMine ? FLinearColor(1.f, 0.62f, 0.05f) : FLinearColor(0.05f, 0.35f, 1.f));
	}
}

void APropertySystem::Save() const
{
	if (!All.ContainsByPredicate([](const FBusiness& One) { return One.bMine; }))
	{
		return; // nothing bought: no file
	}
	if (UNeonTorinoProperties* Saved = Cast<UNeonTorinoProperties>(UGameplayStatics::CreateSaveGameObject(UNeonTorinoProperties::StaticClass())))
	{
		for (int32 i = 0; i < All.Num(); ++i)
		{
			Saved->Till.Add(All[i].Till);
			if (All[i].bMine)
			{
				Saved->Owned.Add(i);
			}
		}
		UGameplayStatics::SaveGameToSlot(Saved, PropertySlot, 0);
	}
}

void APropertySystem::Buy()
{
	if (!All.IsValidIndex(Here) || All[Here].bMine || !Purse)
	{
		return;
	}
	SayTime = SaySeconds;
	Takings = 0;
	bTooDear = Purse->GetMoney() < All[Here].Price;
	if (!bTooDear)
	{
		Purse->Pay(All[Here].Price);
		All[Here].bMine = true;
		Paint(Here);
		Save();
		UE_LOG(LogProperties, Log, TEXT("Bought %s"), All[Here].English);
	}
}

void APropertySystem::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	SayTime = FMath::Max(0.f, SayTime - DeltaSeconds);
	if (!Purse)
	{
		if (TActorIterator<ADeliverySystem> It(GetWorld()); It)
		{
			Purse = *It;
		}
	}
	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = Controller ? Controller->GetPawn() : nullptr;
	Here = INDEX_NONE;
	for (int32 i = 0; i < All.Num(); ++i)
	{
		FBusiness& One = All[i];
		if (One.bMine)
		{
			One.Till = FMath::Min(One.Till + PerMinute(One) * DeltaSeconds / 60.f, PerMinute(One) * TillHolds);
		}
		if (Pawn && FVector2D::Distance(FVector2D(Pawn->GetActorLocation()), One.P) < Radius)
		{
			Here = i;
			if (Purse && One.bMine && One.Till >= 5.f)
			{
				Takings = FMath::FloorToInt(One.Till);
				One.Till -= Takings;
				SayTime = SaySeconds;
				bTooDear = false;
				Purse->Earn(Takings);
				Save();
			}
		}
	}
	NextSave -= DeltaSeconds;
	if (NextSave <= 0.f)
	{
		NextSave = 60.f;
		Save();
	}
}
