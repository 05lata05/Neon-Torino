#include "DeliverySystem.h"

#include "CarHandling.h"
#include "City/CityPeople.h"
#include "City/CityData.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "City/CitySystems.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "LightRing.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "NeonTorinoPawn.h"
#include "RaceRivals.h"
#include "StuntRamps.h"
#include "Transit/CityTraffic.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogDeliveries, Log, All);

namespace
{
	const TCHAR* const SaveSlot = TEXT("NeonTorino");
	constexpr float ResultSeconds = 6.f;
	constexpr float SidewalkZ = 5.f; // cm, tools/export_gltf.mjs
}

FLinearColor ADeliverySystem::ColourOf(EJob Kind)
{
	return Kind == EJob::Taxi ? FLinearColor(0.9f, 0.95f, 1.f) : Kind == EJob::Race ? FLinearColor(1.f, 0.12f, 0.1f) : Kind == EJob::Heist ? FLinearColor(0.65f, 0.25f, 1.f) : FLinearColor(1.f, 0.75f, 0.05f);
}

ADeliverySystem::ADeliverySystem()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderFinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	for (int32 i = 0; i <= Kinds; ++i)
	{
		UStaticMeshComponent* Beam = CreateDefaultSubobject<UStaticMeshComponent>(*FString::Printf(TEXT("Beam%d"), i));
		Beam->SetupAttachment(Root);
		Beam->SetMobility(EComponentMobility::Movable);
		Beam->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Beam->SetCastShadow(false);
		Beam->SetStaticMesh(CylinderFinder.Object);
		Beam->SetVisibility(false);
		Beams.Add(Beam);
	}
	Feet = CreateDefaultSubobject<USceneComponent>(TEXT("Feet"));
	Feet->SetupAttachment(Root);
	Feet->SetMobility(EComponentMobility::Movable);
}

void ADeliverySystem::BeginPlay()
{
	Super::BeginPlay();
	Random.Initialize(FMath::Rand());
	for (int32 i = 0; i <= Kinds; ++i)
	{
		Beams[i]->SetMaterial(0, LightRing::Light(this, i < Kinds ? ColourOf(EJob(i)) : MechanicColour(), 1.f));
	}
	if (const UNeonTorinoSave* Saved = Cast<UNeonTorinoSave>(UGameplayStatics::LoadGameFromSlot(SaveSlot, 0)))
	{
		Money = Saved->Money;
		Deliveries = Saved->Deliveries;
		Fares = Saved->Fares;
		Golds = Saved->Golds;
	}
	Offers[int32(EJob::Taxi)].Pause = 8.f; // one after the other
	Offers[int32(EJob::Race)].Pause = 13.f;
	Offers[int32(EJob::Heist)].Pause = 20.f;

	// the middle of every named stretch of street at least 40 m long
	FCityData Data;
	if (!Data.Load(GetWorld()) || !Roads.Load(GetWorld()))
	{
		SetActorTickEnabled(false);
		return;
	}
	TArray<FVector2D> Nodes;
	for (const TSharedPtr<FJsonValue>& N : Data.Array(TEXT("roadGraph"), TEXT("nodes")))
	{
		double E = 0, S = 0;
		FCityData::ReadPoint(N, E, S);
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
	UE_LOG(LogDeliveries, Log, TEXT("Jobs: %d places, %d euros in the pocket, %d parcels, %d fares, %d gold medals"), Places.Num(), Money, Deliveries, Fares, Golds);
}

const ADeliverySystem::FPlace* ADeliverySystem::Choose(const FVector2D& P, double Min, double Max, const FString& Not)
{
	for (int32 Try = 0; Try < 200 && !Places.IsEmpty(); ++Try)
	{
		const FPlace& Place = Places[Random.RandRange(0, Places.Num() - 1)];
		const double D = FVector2D::Distance(Place.P, P);
		if (D > Min && D < Max && Place.Street != Not)
		{
			return &Place;
		}
	}
	return nullptr;
}

void ADeliverySystem::ShowBeam(EJob Kind, const FVector2D& P, bool bShow)
{
	UStaticMeshComponent* Beam = Beams[int32(Kind)];
	// tall and thin (the basic cylinder is 1 m wide and tall), seen over the parked cars
	Beam->SetWorldLocationAndRotation(FVector(P.X, P.Y, 600.f), FRotator::ZeroRotator);
	Beam->SetWorldScale3D(FVector(1.8f, 1.8f, 12.f));
	Beam->SetVisibility(bShow);
}

void ADeliverySystem::ShowPassenger(const FVector2D& P)
{
	FVector2D At = P;
	ACityPeople* const People = FindSystem<ACityPeople>(GetWorld());
	if (!People || !People->NearestSidewalk(P, 2500.f, At))
	{
		return;
	}
	if (!Passenger.Trunk && !Passenger.Build(this, Feet, Random.RandRange(0, FWalkingBody::NumLooks - 1), 0.f))
	{
		return;
	}
	const FVector2D Look = P - At;
	Feet->SetWorldLocationAndRotation(FVector(At.X, At.Y, SidewalkZ), FRotator(0.f, FMath::RadiansToDegrees(FMath::Atan2(Look.Y, Look.X)), 0.f));
	Feet->SetVisibility(true, true);
}

void ADeliverySystem::Offer(EJob Kind, const FVector2D& P)
{
	FJobOffer& O = Offers[int32(Kind)];
	const FPlace* Place = Choose(P, 8000.0, Kind == EJob::Race ? 40000.0 : 30000.0, FString());
	for (int32 i = 0; Place && i < Kinds; ++i)
	{
		if (Offers[i].bThere && FVector2D::Distance(Offers[i].P, Place->P) < 3000.0)
		{
			Place = nullptr; // not on top of another
		}
	}
	if (!Place)
	{
		O.Pause = 4.f;
		return;
	}
	O.bThere = true;
	O.P = Place->P;
	O.Street = Place->Street;
	ShowBeam(Kind, O.P, true);
	if (Kind == EJob::Taxi)
	{
		ShowPassenger(O.P);
	}
}

void ADeliverySystem::GoTo(const FPlace& Place)
{
	Marker = Place.P;
	Street = Place.Street;
	NextWay = 0.f;
	ShowBeam(Job, Marker, true);
}

bool ADeliverySystem::MakeRace(const FVector2D& P)
{
	// a ring of about 1 km across, towards the side of the district where there is room
	constexpr int32 Num = 8;
	constexpr double Radius = 42000.0;
	const double First = Random.FRandRange(0.f, 2.f * PI);
	for (int32 Try = 0; Try < 12; ++Try)
	{
		const double Turn = First + Try * (2.0 * PI / 12);
		const FVector2D Middle = P + FVector2D(FMath::Cos(Turn), FMath::Sin(Turn)) * Radius;
		Gates.Reset();
		RaceWay.Reset();
		ToFinish.Reset();
		float Length = 0.f;
		FVector2D From = P;
		for (int32 k = 1; k <= Num; ++k)
		{
			const double Angle = Turn + PI + 2.0 * PI * k / Num;
			const FVector2D Wish = Middle + FVector2D(FMath::Cos(Angle), FMath::Sin(Angle)) * Radius;
			const FPlace* Best = nullptr;
			double Least = 13000.0; // farther than this from the ring: the edge of the map
			for (const FPlace& Place : Places)
			{
				const double D = FVector2D::Distance(Place.P, Wish);
				if (D < Least)
				{
					Least = D;
					Best = &Place;
				}
			}
			float Piece = 0.f;
			const TArray<FVector2D> Road = Best ? Roads.Find(From, Best->P, &Piece) : TArray<FVector2D>();
			if (Road.IsEmpty() || Piece > 110000.f || Piece < 6000.f)
			{
				break;
			}
			Gates.Add(*Best);
			for (float& Left : ToFinish)
			{
				Left += Piece;
			}
			ToFinish.Add(0.f);
			RaceWay.Append(Road.GetData() + (RaceWay.IsEmpty() ? 0 : 1), Road.Num() - (RaceWay.IsEmpty() ? 0 : 1));
			Length += Piece;
			From = Best->P;
		}
		if (Gates.Num() == Num)
		{
			RaceLength = Length * 0.01f;
			return true;
		}
	}
	Gates.Reset();
	return false;
}

bool ADeliverySystem::MakeHeist(const FVector2D& P)
{
	// three crates, then the hideout, each on another street
	Gates.Reset();
	FPlace From{P, Offers[int32(EJob::Heist)].Street};
	float Length = 0.f;
	for (int32 k = 0; k < 4; ++k)
	{
		const FPlace* Next = k < 3 ? Choose(From.P, 20000.0, 60000.0, From.Street) : Choose(From.P, 60000.0, 130000.0, From.Street);
		float Piece = 0.f;
		if (!Next || Roads.Find(From.P, Next->P, &Piece).IsEmpty())
		{
			Gates.Reset();
			return false;
		}
		From = *Next;
		Gates.Add(From);
		Length += Piece;
	}
	TimeLeft = Length * 0.01f / 6.f + 150.f; // slow on purpose: there is a chase in it
	return true;
}

void ADeliverySystem::Start(EJob Kind, const FVector2D& P, const ANeonTorinoPawn* Car)
{
	Job = Kind;
	if (Kind == EJob::Race)
	{
		if (!MakeRace(P))
		{
			Offers[int32(Kind)].bThere = false; // no room for a ring here: elsewhere
			Offers[int32(Kind)].Pause = 1.f;
			ShowBeam(Kind, P, false);
			return;
		}
		Gate = 0;
		Medal = 3;
		Reward = RacePrize * 4;
		TimeLeft = RaceLength / LostSpeed;
		Rivals = GetWorld()->SpawnActor<ARaceRivals>();
		if (Rivals)
		{
			Rivals->Begin(RaceWay, {RaceLength / FirstSpeed, RaceLength / SecondSpeed, RaceLength / ThirdSpeed});
		}
	}
	else if (Kind == EJob::Heist)
	{
		if (!MakeHeist(P))
		{
			return; // try again at the next tick
		}
		Gate = 0;
		Reward = 0;
		bFollowed = false;
	}
	else
	{
		const FPlace* Place = Choose(P, 40000.0, 110000.0, Offers[int32(Kind)].Street);
		float Length = 0.f;
		if (!Place || Roads.Find(P, Place->P, &Length).IsEmpty())
		{
			return; // try again at the next tick
		}
		const float Metres = Length * 0.01f;
		const bool bTaxi = Kind == EJob::Taxi;
		Reward = FMath::RoundToInt((bTaxi ? FareBase + FarePerMetre * Metres : ParcelBase + ParcelPerMetre * Metres) / 5.f) * 5;
		FullFare = Reward;
		TimeLeft = bTaxi ? Metres / FareSpeed + FareMargin : Metres / ParcelSpeed + ParcelMargin;
		Gates = {*Place};
		Gate = 0;
	}
	bUnderWay = true;
	Time = 0.f;
	HealthThen = Car && Car->GetHandling() ? Car->GetHandling()->GetHealth() : 100.f;
	for (int32 i = 0; i < Kinds; ++i)
	{
		Offers[i].bThere = false; // one job at a time
		ShowBeam(EJob(i), P, false);
	}
	SeeOff = 0.f;
	Feet->SetVisibility(false, true);
	GoTo(Gates[0]);
	UE_LOG(LogDeliveries, Log, TEXT("Job %d to %s: %.0f s, %d euros, %d gates"), int32(Kind), *Street, TimeLeft, Reward, Gates.Num());
}

void ADeliverySystem::End(bool bDone)
{
	LastResult = bDone && Reward > 0 ? 1 : -1;
	if (IsValid(Rivals))
	{
		Rivals->Finish();
		Rivals = nullptr;
	}
	ResultTime = ResultSeconds;
	if (bDone)
	{
		Money += Reward;
		Deliveries += Job == EJob::Parcel;
		Fares += Job == EJob::Taxi;
		Golds += Job == EJob::Race && Medal == 3;
		Save();
	}
	if (Job == EJob::Taxi)
	{
		ShowPassenger(Marker); // got out
		SeeOff = 12.f;
	}
	ShowBeam(Job, Marker, false);
	bUnderWay = false;
	Way.Reset();
	const float Pauses[Kinds] = {6.f, 13.f, 18.f, 26.f};
	for (int32 i = 0; i < Kinds; ++i)
	{
		Offers[i].Pause = Pauses[i];
	}
}

void ADeliverySystem::Pay(int32 Euros)
{
	Money = FMath::Max(0, Money - Euros);
	Save();
}

void ADeliverySystem::Arrested(int32 Euros)
{
	Pay(Euros);
	if (bUnderWay && Job == EJob::Heist)
	{
		End(false);
	}
}

void ADeliverySystem::Earn(int32 Euros)
{
	Money += FMath::Max(0, Euros);
	Save();
}

void ADeliverySystem::Save() const
{
	if (UNeonTorinoSave* Saved = Cast<UNeonTorinoSave>(UGameplayStatics::CreateSaveGameObject(UNeonTorinoSave::StaticClass())))
	{
		Saved->Money = Money;
		Saved->Deliveries = Deliveries;
		Saved->Fares = Fares;
		Saved->Golds = Golds;
		UGameplayStatics::SaveGameToSlot(Saved, SaveSlot, 0);
	}
}

void ADeliverySystem::MindTheCar(float Dt, const FVector2D& P, const ANeonTorinoPawn* Car, bool bStill)
{
	ExtraTime = FMath::Max(0.f, ExtraTime - Dt);
	MechanicPause -= Dt;
	UCarHandling* Handling = Car ? Car->GetHandling() : nullptr;
	if (const int32 Prize = Handling ? Handling->TakeDrift() : 0; Prize > 0)
	{
		Money += Prize;
		Extra = Prize;
		ExtraTime = 3.f;
		bRepaired = false;
		Jump = 0.f;
		Save();
		UE_LOG(LogDeliveries, Log, TEXT("Slide: %d euros"), Prize);
	}
	FVector From;
	if (const float Metres = Handling ? Handling->TakeJump(From) : 0.f; Metres > 0.f)
	{
		AStuntRamps* const Ramps = FindSystem<AStuntRamps>(GetWorld());
		Extra = FMath::Min(120, FMath::RoundToInt(Metres * 3.f)) + (Ramps ? Ramps->Flown(From, Metres) : 0);
		Money += Extra;
		ExtraTime = 4.f;
		bRepaired = false;
		Jump = Metres;
		Save();
		UE_LOG(LogDeliveries, Log, TEXT("Jump: %.1f m, %d euros"), Metres, Extra);
	}
	const bool bNeeded = Handling && Handling->GetHealth() < MechanicFrom;
	if (bMechanic && (!bNeeded || FVector2D::Distance(P, Mechanic) > 45000.0))
	{
		bMechanic = false;
		Beams[Kinds]->SetVisibility(false);
	}
	if (!bNeeded)
	{
		return;
	}
	if (!bMechanic)
	{
		if (MechanicPause > 0.f)
		{
			return;
		}
		MechanicPause = 1.f;
		const FPlace* Place = Choose(P, 6000.0, 25000.0, FString());
		for (int32 i = 0; Place && i < Kinds; ++i)
		{
			if ((Offers[i].bThere && FVector2D::Distance(Offers[i].P, Place->P) < 3000.0) || (bUnderWay && FVector2D::Distance(Marker, Place->P) < 3000.0))
			{
				Place = nullptr;
			}
		}
		if (!Place)
		{
			return;
		}
		bMechanic = true;
		Mechanic = Place->P;
		MechanicStreet = Place->Street;
		UStaticMeshComponent* Beam = Beams[Kinds];
		Beam->SetWorldLocationAndRotation(FVector(Mechanic.X, Mechanic.Y, 600.f), FRotator::ZeroRotator);
		Beam->SetWorldScale3D(FVector(1.8f, 1.8f, 12.f));
		Beam->SetVisibility(true);
		UE_LOG(LogDeliveries, Log, TEXT("Mechanic in %s"), *MechanicStreet);
	}
	RepairPrice = FMath::Min(Money, FMath::RoundToInt((100.f - Handling->GetHealth()) * RepairPerPoint));
	if (bStill && FVector2D::Distance(P, Mechanic) < MarkerRadius)
	{
		Handling->Repair();
		Extra = -RepairPrice;
		bRepaired = true;
		Jump = 0.f;
		ExtraTime = 4.f;
		Pay(RepairPrice);
		bMechanic = false;
		Beams[Kinds]->SetVisibility(false);
		UE_LOG(LogDeliveries, Log, TEXT("Car mended for %d euros"), RepairPrice);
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
	const ANeonTorinoPawn* Car = Cast<ANeonTorinoPawn>(Pawn);
	const FVector At = Pawn->GetActorLocation();
	const FVector2D P(At.X, At.Y);
	const bool bStill = Pawn->GetVelocity().Size() < 200.0;
	ResultTime = FMath::Max(0.f, ResultTime - DeltaSeconds);
	if (SeeOff > 0.f)
	{
		SeeOff -= DeltaSeconds;
		if (SeeOff <= 0.f)
		{
			Feet->SetVisibility(false, true);
		}
	}

	MindTheCar(DeltaSeconds, P, Car, bStill);

	if (!bUnderWay)
	{
		for (int32 i = 0; i < Kinds; ++i)
		{
			FJobOffer& O = Offers[i];
			const EJob Kind = EJob(i);
			if (!O.bThere)
			{
				O.Pause -= DeltaSeconds;
				if (O.Pause <= 0.f)
				{
					Offer(Kind, P);
				}
				continue;
			}
			const double Distance = FVector2D::Distance(P, O.P);
			if (Distance > 60000.0) // left behind: another one nearer
			{
				O.bThere = false;
				O.Pause = 1.f;
				ShowBeam(Kind, O.P, false);
			}
			else if (Distance < MarkerRadius && (Kind == EJob::Parcel || (Car && (Kind == EJob::Race || bStill))))
			{
				Start(Kind, P, Car);
				break;
			}
		}
		return;
	}

	Time += DeltaSeconds;
	TimeLeft -= DeltaSeconds;
	NextWay -= DeltaSeconds;
	if (NextWay <= 0.f)
	{
		NextWay = Job == EJob::Race ? 0.25f : 1.f;
		Way = Roads.Find(P, Marker);
	}
	if (Job == EJob::Taxi && Car && Car->GetHandling())
	{
		// a ride with bumps is worth less, never under a third
		const float Lost = FMath::Max(0.f, HealthThen - Car->GetHandling()->GetHealth());
		Reward = FMath::RoundToInt(FullFare * FMath::Clamp(1.f - Lost * FarePerDamage, 0.34f, 1.f));
	}
	else if (Job == EJob::Race)
	{
		if (IsValid(Rivals) && NextWay >= 0.25f && !Way.IsEmpty()) // the way was just worked out again
		{
			float Left = ToFinish.IsValidIndex(Gate) ? ToFinish[Gate] : 0.f;
			for (int32 i = 0; i + 1 < Way.Num(); ++i)
			{
				Left += float(FVector2D::Distance(Way[i], Way[i + 1]));
			}
			Rivals->SetPlayerLeft(Left);
			Medal = FMath::Max(0, 3 - Rivals->GetAhead());
		}
		Reward = RacePrize * (Medal == 3 ? 4 : Medal);
	}
	const bool bThere = FVector2D::Distance(P, Marker) < MarkerRadius * (Job == EJob::Race ? 1.6f : 1.f);
	ACityTraffic* const Police = FindSystem<ACityTraffic>(GetWorld());
	bFollowed = Job == EJob::Heist && Gate == 3 && bThere && Police && Police->GetWanted() > 0;
	if (bThere && !bFollowed && (Job == EJob::Parcel || (Car && (Job == EJob::Race || bStill))))
	{
		if (Job == EJob::Heist && Gate < 3)
		{
			Reward += CratePrize;
			if (Police)
			{
				Police->AddHeat(Gate + 2); // two stars, then three, then four
			}
			UE_LOG(LogDeliveries, Log, TEXT("Crate %d of 3"), Gate + 1);
		}
		if (++Gate < Gates.Num())
		{
			GoTo(Gates[Gate]);
		}
		else
		{
			End(true);
		}
	}
	else if (TimeLeft <= 0.f)
	{
		End(false);
	}
}
