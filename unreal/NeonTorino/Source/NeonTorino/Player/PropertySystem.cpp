#include "PropertySystem.h"

#include "City/SantaRitaData.h"
#include "DeliverySystem.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "LightRing.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogProperties, Log, All);

namespace
{
	const TCHAR* const PropertySlot = TEXT("NeonTorinoProperties");
	constexpr float SaySeconds = 4.f;
}

APropertySystem::APropertySystem()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeFinder(TEXT("/Engine/BasicShapes/Cube.Cube"));
	Cube = CubeFinder.Object;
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
	const UNeonTorinoProperties* Saved = Cast<UNeonTorinoProperties>(UGameplayStatics::LoadGameFromSlot(PropertySlot, 0));
	for (const TSharedPtr<FJsonValue>& V : Data.Array(TEXT("places"), TEXT("businesses")))
	{
		const TSharedPtr<FJsonObject> Row = V->AsObject();
		double East, South;
		FBusiness One;
		if (!Row.IsValid() || !Row->TryGetStringField(TEXT("id"), One.Id) || !FSantaRitaData::ReadPoint(Row->TryGetField(TEXT("at")), East, South))
		{
			continue;
		}
		const int32 i = All.Num();
		Row->TryGetStringField(TEXT("it"), One.Italian);
		Row->TryGetStringField(TEXT("en"), One.English);
		Row->TryGetNumberField(TEXT("price"), One.Price);
		float Yaw = 0.f;
		Data.StreetNear(East, South, 35.0, One.P, Yaw, One.Street);
		if (Saved && Saved->Tills.IsEmpty()) // saved before January 2027, by number
		{
			One.bMine = Saved->Owned.Contains(i);
			One.Till = Saved->Till.IsValidIndex(i) ? Saved->Till[i] : 0.f;
		}
		else if (const float* Euros = Saved ? Saved->Tills.Find(One.Id) : nullptr)
		{
			One.bMine = true;
			One.Till = *Euros;
		}
		All.Add(One);
		UInstancedStaticMeshComponent* Ring = NewObject<UInstancedStaticMeshComponent>(this);
		Ring->SetupAttachment(Root);
		Ring->SetMobility(EComponentMobility::Movable);
		Ring->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Ring->SetCastShadow(false);
		Ring->SetStaticMesh(Cube);
		Ring->RegisterComponent();
		Rings.Add(Ring);
		Ring->SetWorldLocation(FVector(One.P.X, One.P.Y, 12.f));
		LightRing::Build(*Rings[i], Radius * 0.7f);
		Rings[i]->SetMaterial(0, LightRing::Light(this, FLinearColor::Blue, 0.f));
		Paint(i);
		UE_LOG(LogProperties, Log, TEXT("%s in %s: %d euros%s"), *One.English, *One.Street, One.Price, One.bMine ? TEXT(", mine") : TEXT(""));
	}
}

void APropertySystem::EndPlay(const EEndPlayReason::Type Reason)
{
	Save();
	Super::EndPlay(Reason);
}

void APropertySystem::Paint(int32 Index)
{
	if (UMaterialInstanceDynamic* M = Cast<UMaterialInstanceDynamic>(Rings[Index]->GetMaterial(0)))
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
		for (const FBusiness& One : All)
		{
			if (One.bMine)
			{
				Saved->Tills.Add(One.Id, One.Till);
			}
		}
		UGameplayStatics::SaveGameToSlot(Saved, PropertySlot, 0);
	}
}

int32 APropertySystem::Rob(int32 Index, float Seconds)
{
	if (!All.IsValidIndex(Index))
	{
		return 0;
	}
	const int32 Gone = FMath::FloorToInt(All[Index].Till);
	All[Index].Till = 0.f;
	All[Index].Shut = Seconds;
	Save();
	return Gone;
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
		UE_LOG(LogProperties, Log, TEXT("Bought %s"), *All[Here].English);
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
		One.Shut = FMath::Max(0.f, One.Shut - DeltaSeconds);
		if (One.bMine && One.Shut <= 0.f)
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
