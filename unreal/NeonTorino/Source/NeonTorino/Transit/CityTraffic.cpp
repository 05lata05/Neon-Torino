#include "CityTraffic.h"
#include "CityTrafficParts.h"

#include "NeonTorinoPlayerController.h"
#include "City/CityWeather.h"
#include "CarModels.h"
#include "Player/CarDents.h"
#include "Player/CarSpecs.h"
#include "Player/OnFootPlayer.h"
#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "City/CitySystems.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY(LogCityTraffic);

namespace
{
	constexpr float CurveSpeed = 480.f;                   // cm/s in the junctions
	constexpr float ChaseSpeed = 1900.f, ChaseCurveSpeed = 750.f; // cm/s, police
	constexpr float WreckTime = 20.f;                     // seconds a wreck stays
	constexpr float FrontDoor = 150.f;                    // from the front axle to where the pole should be

	FVector2D Bezier(const FVector2D& A, const FVector2D& C, const FVector2D& B, float T)
	{
		return A * ((1 - T) * (1 - T)) + C * (2 * T * (1 - T)) + B * (T * T);
	}
}

using namespace CityTrafficParts;

ACityTraffic::ACityTraffic()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeFinder(TEXT("/Engine/BasicShapes/Cube.Cube"));
	Cube = CubeFinder.Object;
}

void ACityTraffic::BeginPlay()
{
	Super::BeginPlay();
	Random.Initialize(FMath::Rand());
	if (!ReadRoads())
	{
		SetActorTickEnabled(false);
		return;
	}
	FindArt();
	MakeSignals();
	Cars.SetNum(NumCars + PoliceCars[5]); // the last ones are the police, off the streets until needed
	int32 Placed = 0;
	for (int32 i = 0; i < Cars.Num(); ++i)
	{
		Cars[i].bPolice = i >= NumCars;
		Cars[i].bBus = i < FMath::Min(NumBuses, NumCars) && BodyMeshes[CarModels::Bus];
		Cars[i].Model = Cars[i].bPolice ? CarModels::Police : Cars[i].bBus ? CarModels::Bus : UCarSpecs::Pick(Random.FRand());
		MakeCar(Cars[i]);
		if (Cars[i].bPolice)
		{
			Cars[i].Body->SetVisibility(false, true);
			Cars[i].Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
		else
		{
			Placed += Spawn(i, true);
		}
	}
	UE_LOG(LogCityTraffic, Log, TEXT("Traffic: %d cars on %d edges and %d junctions, %s"), Placed, Edges.Num(), Nodes.Num(),
		BodyMeshes.ContainsByPredicate([](const TObjectPtr<UStaticMesh>& Mesh) { return !Mesh; }) ? TEXT("some models missing (boxes)") : TEXT("art models in use"));
}

bool ACityTraffic::InView(const FVector2D& Place) const
{
	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	if (!Controller)
	{
		return false;
	}
	FVector Eye;
	FRotator View;
	Controller->GetPlayerViewPoint(Eye, View);
	const FVector Look = View.Vector();
	return FVector2D::DotProduct((Place - FVector2D(Eye.X, Eye.Y)).GetSafeNormal(), FVector2D(Look.X, Look.Y).GetSafeNormal()) > 0.3;
}

void ACityTraffic::FindArt()
{
	for (int32 i = 0; i < CarModels::Num; ++i)
	{
		BodyMeshes.Add(CarModels::LoadBody(i));
	}
	WheelMesh = CarModels::LoadWheel();
	for (UMaterialInterface* Paint : CarModels::LoadPaints())
	{
		Paints.Add(Paint);
	}
}

void ACityTraffic::MakeCar(FTrafficCar& Car)
{
	const FCarModel& Model = CarModels::Get(Car.Model);
	UStaticMesh* Mesh = BodyMeshes[Car.Model];
	Car.Body = NewObject<UStaticMeshComponent>(this);
	Car.Body->SetupAttachment(Root);
	Car.Body->SetUsingAbsoluteLocation(true);
	Car.Body->SetUsingAbsoluteRotation(true);
	Car.Body->SetMobility(EComponentMobility::Movable);
	Car.Body->SetStaticMesh(Mesh ? Mesh : Cube.Get());
	if (!Mesh)
	{
		Car.Body->SetRelativeScale3D(FVector(Model.HalfLength / 50.f, 1.7f, 1.4f));
	}
	else if (!Paints.IsEmpty() && !Car.bPolice && !Car.bBus)
	{
		// the paint is the first slot, white the first paint: Turin's taxis and most vans
		const bool bWhite = Car.Model == CarModels::Taxi || (Car.Model == CarModels::Van && Random.FRand() < 0.75f);
		Car.Body->SetMaterial(0, Paints[bWhite ? 0 : Random.RandRange(0, Paints.Num() - 1)]);
	}
	Car.Body->SetCustomPrimitiveDataFloat(0, 1.f); // lights on (CarOn in unreal/scripts/weather_materials.py)
	// a moving obstacle for the player, the people and the trams' look-ahead
	Car.Body->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	Car.Body->SetCollisionObjectType(ECC_Vehicle);
	Car.Body->SetNotifyRigidBodyCollision(true);
	Car.Body->OnComponentHit.AddDynamic(this, &ACityTraffic::OnCarHit);
	Car.Body->RegisterComponent();
	if (Mesh && WheelMesh)
	{
		for (int32 k = 0; k < 4; ++k)
		{
			UStaticMeshComponent* Wheel = NewObject<UStaticMeshComponent>(this);
			Wheel->SetupAttachment(Car.Body);
			Wheel->SetMobility(EComponentMobility::Movable);
			Wheel->SetStaticMesh(WheelMesh);
			Wheel->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Wheel->SetRelativeLocation(FVector(k < 2 ? Model.FrontAxle : Model.RearAxle, (k % 2 ? 1.f : -1.f) * Model.HalfTrack, Model.WheelRadius));
			Wheel->SetRelativeScale3D(FVector(Model.WheelRadius / 30.f, 1.f, Model.WheelRadius / 30.f));
			Wheel->RegisterComponent();
			Car.Wheels.Add(Wheel);
		}
	}
	if (UStaticMesh* Glass = CarModels::LoadGlass(Car.Model))
	{
		UStaticMeshComponent* Panes = NewObject<UStaticMeshComponent>(this);
		Panes->SetupAttachment(Car.Body);
		Panes->SetMobility(EComponentMobility::Movable);
		Panes->SetStaticMesh(Glass);
		Panes->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Panes->RegisterComponent();
	}
	if (Mesh && Car.bBus)
	{
		MakeBusParts(Car);
		MoveDoors(Car, 0.f);
	}
}

float ACityTraffic::Nose(const FTrafficCar& Car)
{
	const FCarModel& Model = CarModels::Get(Car.Model);
	return Model.HalfLength - (Car.bBus ? Model.FrontAxle : 0.f);
}

void ACityTraffic::Follow(FTrafficCar& Car)
{
	Car.Heading = Car.Dir;
	Car.Middle = Car.P;
	if (Car.bBus)
	{
		const FCarModel& Model = CarModels::Get(Car.Model);
		const FVector2D Along = Car.P - Car.Tail;
		Car.Heading = Along.SizeSquared() > 1.0 ? Along.GetSafeNormal() : Car.Dir;
		Car.Tail = Car.P - Car.Heading * (Model.FrontAxle - Model.RearAxle);
		Car.Middle = Car.P - Car.Heading * Model.FrontAxle;
	}
}

int32 ACityTraffic::ChooseNext(int32 Index, bool bBus)
{
	const FEdge& Edge = Edges[Index];
	const FNode& Node = Nodes[Edge.To];
	TArray<int32, TInlineAllocator<8>> Options;
	for (int32 Out : Node.Out)
	{
		if (Edges[Out].To != Edge.From && (!bBus || Edges[Out].bBus))
		{
			for (int32 k = 0; bBus && Edges[Out].bBusy && k < 6; ++k)
			{
				Options.Add(Out); // the side streets only to get from one to the next
			}
			Options.Add(Out);
			if (FVector2D::DotProduct(Edges[Out].Dir, Edge.Dir) > 0.8)
			{
				Options.Add(Out); // straight on twice as likely as a turn
			}
		}
	}
	if (Options.IsEmpty())
	{
		// dead end: back the other way if there is one (INDEX_NONE at the edge of the map: the car is moved elsewhere)
		return Node.Out.IsEmpty() ? INDEX_NONE : Node.Out[0];
	}
	return Options[Random.RandRange(0, Options.Num() - 1)];
}

void ACityTraffic::LaneOf(int32 Index, float Lane, FVector2D& OutStart, FVector2D& OutEnd) const
{
	const FEdge& Edge = Edges[Index];
	const FVector2D Right(-Edge.Dir.Y, Edge.Dir.X); // Unreal: X forward, Y right
	const FVector2D Side = Right * (Edge.Offset + Edge.Spread * Lane);
	OutStart = Edge.A + Edge.Dir * Edge.Trim + Side;
	OutEnd = Edge.B - Edge.Dir * Edge.Trim + Side;
}

void ACityTraffic::Release(int32 Index)
{
	for (FNode& Node : Nodes)
	{
		if (Node.Holder == Index)
		{
			Node.Holder = INDEX_NONE;
		}
	}
}

bool ACityTraffic::Spawn(int32 Index, bool bAnywhere)
{
	FTrafficCar& Car = Cars[Index];
	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	FVector Eye = FVector::ZeroVector;
	FRotator View = FRotator::ZeroRotator;
	if (Controller)
	{
		Controller->GetPlayerViewPoint(Eye, View);
	}
	const FVector2D Player(Eye.X, Eye.Y), Look(View.Vector().X, View.Vector().Y);
	// a bus: the lines in service that pass near the player, each with its edges there
	const bool bOnLine = Car.bBus && !BusLines.IsEmpty();
	TArray<int32> Running;
	TArray<TArray<int32>> Near;
	if (bOnLine)
	{
		TArray<int32> Service;
		FindRunning(Service);
		for (const int32 Which : Service)
		{
			const TArray<int32>& Steps = BusLines[Which].Steps;
			TArray<int32> Here;
			for (int32 k = 0; k + 1 < Steps.Num(); ++k)
			{
				const FEdge& Edge = Edges[Steps[k]];
				if (Edge.Length >= 1500.f && FVector2D::Distance(FMath::ClosestPointOnSegment2D(Player, Edge.A, Edge.B), Player) < DespawnDistance * 0.9)
				{
					Here.Add(k);
				}
			}
			if (!Here.IsEmpty())
			{
				Running.Add(Which);
				Near.Add(MoveTemp(Here));
			}
		}
	}
	TArray<int32> Around; // for the others, the edges near the player
	if (!bOnLine)
	{
		EdgesNear(Player, DespawnDistance, Around); // a little more than the cars need: their lane is beside the axis
	}
	for (int32 Try = 0; Try < (!bOnLine ? (Around.IsEmpty() ? 0 : 60) : Running.IsEmpty() ? 0 : 120); ++Try)
	{
		int32 E = INDEX_NONE, NewLine = INDEX_NONE, NewStep = 0;
		if (bOnLine)
		{
			const int32 Pick = Random.RandRange(0, Running.Num() - 1);
			NewLine = Running[Pick];
			NewStep = Near[Pick][Random.RandRange(0, Near[Pick].Num() - 1)];
			E = BusLines[NewLine].Steps[NewStep];
			// rather a line that has no bus here yet
			if (Try < 60 && Cars.ContainsByPredicate([&](const FTrafficCar& Other) { return &Other != &Car && Other.Edge != INDEX_NONE && Other.Line == NewLine; }))
			{
				continue;
			}
		}
		else
		{
			E = Around[Random.RandRange(0, Around.Num() - 1)];
		}
		if (Edges[E].Length < 1500.f || (Car.bBus && !bOnLine && !(Edges[E].bBus && Edges[E].bBusy)))
		{
			continue;
		}
		FVector2D A, B;
		const float Lane = Car.bBus || Random.RandRange(0, 1) ? 1.f : -1.f; // buses keep to the right
		LaneOf(E, Lane, A, B);
		const float Length = float(FVector2D::Distance(A, B));
		const float S = Random.FRandRange(0.f, Length * 0.8f);
		const FVector2D P = A + Edges[E].Dir * S;
		const double D = FVector2D::Distance(P, Player);
		if (D > DespawnDistance * 0.92 || D < (bAnywhere ? 3000.0 : SpawnDistance))
		{
			continue;
		}
		// rather a bus that comes nearer than one that is leaving
		if (bOnLine && !bAnywhere && Try < 90)
		{
			const FBusLine& BusLine = BusLines[NewLine];
			bool bComing = FVector2D::Distance(Edges[E].B, Player) < D - 1000.0;
			for (int32 k = NewStep + 1; k < BusLine.Steps.Num() && !bComing && BusLine.Begins[k] < BusLine.Begins[NewStep] + 50000.f; ++k)
			{
				bComing = FVector2D::Distance(Edges[BusLine.Steps[k]].B, Player) < D - 1000.0;
			}
			if (!bComing)
			{
				continue;
			}
		}
		// in front of the camera only when far away
		if (!bAnywhere && D < DespawnDistance * 0.7 && FVector2D::DotProduct((P - Player).GetSafeNormal(), Look) > 0.3)
		{
			continue;
		}
		if (Cars.ContainsByPredicate([&](const FTrafficCar& Other)
			{ return &Other != &Car && Other.Edge != INDEX_NONE && FVector2D::DistSquared(Other.Middle, P) < FMath::Square(Car.bBus || Other.bBus ? 2000.0 : 1400.0); }))
		{
			continue;
		}
		Release(Index);
		UCarDents::Clear(Car.Body);
		Car.Body->SetSimulatePhysics(false);
		Car.Edge = E;
		Car.Line = NewLine;
		Car.Step = NewStep;
		Car.Next = NextOf(Car);
		Car.Lane = Lane;
		Car.bTurning = false;
		Car.S = S;
		Car.Speed = Edges[E].Limit * 0.7f;
		Car.Clear = 1e9f;
		Car.Stuck = 0.f;
		Car.WreckedAt = -1.f;
		Car.Strength = Car.bBus ? 300.f : 100.f;
		Car.P = P;
		Car.Dir = Edges[E].Dir;
		Car.Tail = P - Car.Dir * 1000.0;
		Car.Served = INDEX_NONE;
		Car.Halt = 0.f;
		if (Car.Line != INDEX_NONE)
		{
			// the stops already behind it
			const float Along = AlongLine(Car) + FrontDoor;
			const TArray<float>& Stops = BusLines[Car.Line].Stops;
			while (Stops.IsValidIndex(Car.Served + 1) && Stops[Car.Served + 1] < Along)
			{
				++Car.Served;
			}
		}
		Follow(Car);
		Car.Body->SetVisibility(true, true);
		if (Car.bBus)
		{
			WriteSign(Car);
			MoveDoors(Car, 0.f);
			FillBus(Car);
		}
		Car.Body->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		Pose(Car, 0.f);
		return true;
	}
	// no place found now: parked out of sight until the next try
	Release(Index);
	Car.Edge = INDEX_NONE;
	Car.Line = INDEX_NONE;
	Car.Body->SetSimulatePhysics(false);
	Car.Body->SetVisibility(false, true);
	Car.Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	return false;
}

void ACityTraffic::GetDrivingCars(TArray<FTransform>& Out) const
{
	for (const FTrafficCar& Car : Cars)
	{
		if (Car.Body && Car.Edge != INDEX_NONE && Car.WreckedAt < 0.f)
		{
			// where the middle of a car with the same front would be
			const float Longer = CarModels::Get(Car.Model).HalfLength - 200.f;
			Out.Emplace(Car.Body->GetComponentRotation(), Car.Body->GetComponentLocation() + Car.Body->GetForwardVector() * FMath::Max(0.f, Longer));
		}
	}
}

float ACityTraffic::SweepAhead(const FTrafficCar& Car) const
{
	const float Reach = 600.f + Car.Speed * 2.f;
	const FVector Dir(Car.Dir.X, Car.Dir.Y, 0.f);
	const FVector Start = FVector(Car.P.X, Car.P.Y, RoadZ + 80.f) + Dir * (Nose(Car) + 40.f);
	FCollisionObjectQueryParams Objects;
	Objects.AddObjectTypesToQuery(ECC_Pawn);
	Objects.AddObjectTypesToQuery(ECC_Vehicle);
	Objects.AddObjectTypesToQuery(ECC_PhysicsBody);
	Objects.AddObjectTypesToQuery(ECC_WorldDynamic);
	// the traffic's own cars are handled by the gap rule in Drive
	FCollisionQueryParams Params(SCENE_QUERY_STAT(TrafficAhead), false, this);
	FHitResult Hit;
	if (GetWorld()->SweepSingleByObjectType(Hit, Start, Start + Dir * Reach, Dir.ToOrientationQuat(), Objects,
			FCollisionShape::MakeBox(FVector(20.f, Car.bBus ? 130.f : 95.f, 50.f)), Params))
	{
		return Hit.Distance;
	}
	return 1e9f;
}

void ACityTraffic::Pose(FTrafficCar& Car, float Dt)
{
	Follow(Car);
	const float Yaw = FMath::RadiansToDegrees(FMath::Atan2(float(Car.Heading.Y), float(Car.Heading.X)));
	const bool bModel = BodyMeshes[Car.Model] != nullptr;
	const FVector At(Car.Middle.X, Car.Middle.Y, RoadZ + (bModel ? 0.f : 75.f)); // the models have their pivot on the ground
	const float Before = float(Car.Body->GetComponentRotation().Yaw);
	Car.Body->SetWorldLocationAndRotation(At, FRotator(0.f, Yaw, 0.f), false, nullptr, ETeleportType::None);
	const FCarModel& Model = CarModels::Get(Car.Model);
	Car.Spin = FMath::Fmod(Car.Spin + FMath::RadiansToDegrees(Car.Speed * Dt / Model.WheelRadius), 360.f);
	// front wheels: the angle that makes the car turn as it does (bicycle model)
	const float Turn = Dt > 0.f && Car.Speed > 30.f ? FMath::DegreesToRadians(FMath::FindDeltaAngleDegrees(Before, Yaw)) / (Car.Speed * Dt) : 0.f;
	const float Steer = FMath::Clamp(FMath::RadiansToDegrees(FMath::Atan(Turn * (Model.FrontAxle - Model.RearAxle))), -35.f, 35.f);
	for (int32 k = 0; k < Car.Wheels.Num(); ++k)
	{
		// the outside of the model is towards +Y: the wheels on the left are turned round, and roll the other way
		const bool bLeft = k % 2 == 0;
		const FQuat Roll(FVector::RightVector, FMath::DegreesToRadians(bLeft ? -Car.Spin : Car.Spin));
		const FQuat Side(FVector::UpVector, FMath::DegreesToRadians((bLeft ? 180.f : 0.f) + (k < 2 ? Steer : 0.f)));
		Car.Wheels[k]->SetRelativeRotation(Side * Roll);
	}
}

void ACityTraffic::Drive(int32 Index, float Dt, const FVector& Player)
{
	FTrafficCar& Car = Cars[Index];
	const float Now = float(GetWorld()->GetTimeSeconds());
	const double Away = FVector2D::Distance(Car.P, FVector2D(Player.X, Player.Y));
	if (Car.WreckedAt >= 0.f)
	{
		const FVector At = Car.Body->GetComponentLocation();
		Car.P = Car.Middle = FVector2D(At.X, At.Y);
		if (Now - Car.WreckedAt > WreckTime && Away > 4000.0)
		{
			Spawn(Index, false);
		}
		return;
	}
	if (Car.bPolice && Index - NumCars >= PoliceWanted() && Away > 6000.0)
	{
		// no longer needed: gone when nobody looks
		Car.Edge = INDEX_NONE;
		Car.Body->SetVisibility(false, true);
		Car.Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		return;
	}
	const bool bUnseen = Away > SpawnDistance || (Away > 4000.0 && !InView(Car.P));
	if (Away > DespawnDistance || (Car.Next == INDEX_NONE && (!Car.bBus || bUnseen)) ||
		(Car.bBus && !BusLines.IsEmpty() && Car.Line == INDEX_NONE && bUnseen)) // out of service: to another line
	{
		Spawn(Index, false);
		return;
	}
	if (Car.Next == INDEX_NONE)
	{
		// a bus at the edge of the map: it waits at the end of the road until nobody looks
		FVector2D From, To;
		LaneOf(Car.Edge, Car.Lane, From, To);
		const float Left = FMath::Min(float(FVector2D::Distance(From, To)) - Nose(Car) - Car.S, SweepAhead(Car) - 200.f);
		Car.Speed = FMath::Min(Car.Speed, FMath::Sqrt(2.f * Braking * 0.7f * FMath::Max(0.f, Left)));
		Car.S += Car.Speed * Dt;
		Car.P = From + Edges[Car.Edge].Dir * Car.S;
		Car.Dir = Edges[Car.Edge].Dir;
		Pose(Car, Dt);
		return;
	}

	FVector2D A, B, NA, NB;
	LaneOf(Car.Edge, Car.Lane, A, B);
	LaneOf(Car.Next, Car.Lane, NA, NB);
	const FEdge& Edge = Edges[Car.Edge];
	const FEdge& NextEdge = Edges[Car.Next];
	FNode& Node = Nodes[Edge.To];
	const float LaneLength = FMath::Max(1.f, float(FVector2D::Distance(A, B)));
	const float Front = Nose(Car);
	const float Bend = float(FVector2D::DotProduct(Edge.Dir, NextEdge.Dir));
	const float Cruise = Car.bPolice ? ChaseSpeed : Edge.Limit;
	const float InCurve = Car.bPolice ? ChaseCurveSpeed : CurveSpeed;

	float Target = Car.bTurning ? (Bend > 0.9f ? Cruise : InCurve) : Cruise;
	auto StopWithin = [this, &Target](float Distance)
	{
		Target = FMath::Min(Target, Distance <= 0.f ? 0.f : FMath::Sqrt(2.f * Braking * 0.7f * Distance));
	};

	// the zebras of this edge and of the next one: before them for who crosses
	float ToZebra = 1e9f; // the first one before the junction
	auto GiveWay = [&](const FEdge& On, float Gone)
	{
		for (const TPair<float, int32>& Z : On.Zebras)
		{
			const float ToIt = Z.Key - Gone - Front - 230.f; // it is 3 m deep
			if (ToIt < -130.f)
			{
				continue;
			}
			if (&On == &Edge)
			{
				ToZebra = FMath::Min(ToZebra, ToIt);
			}
			if (Now - Zebras[Z.Value].ClaimedAt < 0.6f && Car.Speed * Car.Speed / (2.f * Braking) < ToIt + 120.f)
			{
				StopWithin(ToIt);
			}
		}
	};
	if (!Car.bPolice)
	{
		if (!Car.bTurning)
		{
			GiveWay(Edge, Car.S + Edge.Trim);
		}
		const FVector2D Bow = Corner(B, Edge.Dir, NA, NextEdge.Dir);
		GiveWay(NextEdge, NextEdge.Trim - ((Car.bTurning ? 0.f : LaneLength) + CurveLength(B, Bow, NA) - Car.S));
	}

	if (!Car.bTurning)
	{
		const float ToEnd = LaneLength - Car.S;
		if (Bend < 0.9f)
		{
			// slow down for the bend
			Target = FMath::Min(Target, FMath::Sqrt(InCurve * InCurve + 2.f * Braking * 0.5f * FMath::Max(0.f, ToEnd)));
		}
		const float ToLine = ToEnd - Front;
		// a bus without lines and its next stop: the front door at the pole
		for (int32 k = 0; Car.bBus && BusLines.IsEmpty() && k < Edge.Stops.Num(); ++k)
		{
			const float ToStop = Edge.Stops[k] - Edge.Trim - FrontDoor - Car.S;
			if (k <= Car.Served || ToStop < -150.f)
			{
				continue;
			}
			StopWithin(ToStop - 10.f);
			if (ToStop < 60.f && Car.Speed < 40.f)
			{
				Car.Served = k;
				Car.Halt = Random.FRandRange(6.f, 11.f);
			}
			break;
		}
		if (Node.Degree > 2 && ToLine < 2500.f && !Car.bPolice)
		{
			if (Node.bLights)
			{
				// a car too close to stop goes through
				// and so does one already inside the junction
				if (Nodes[Edge.From].Group != Node.Group && RedLight(Node, Edge.Dir) && ToLine > -100.f && Car.Speed * Car.Speed / (2.f * Braking) < ToLine + 150.f)
				{
					StopWithin(ToZebra < ToLine ? FMath::Max(0.f, ToZebra) : ToLine);
				}
			}
			else if (ToLine < 900.f)
			{
				if (Node.Holder != INDEX_NONE && Node.Holder != Index && Now - Node.HeldAt > 8.f)
				{
					Node.Holder = INDEX_NONE; // it never got through: do not block the junction for ever
				}
				if (Node.Holder == INDEX_NONE)
				{
					Node.Holder = Index;
					Node.HeldAt = Now;
				}
				else if (Node.Holder != Index && FVector2D::DotProduct(Cars[Node.Holder].Dir, Car.Dir) < 0.8)
				{
					StopWithin(ToLine); // the ones behind the holder follow it through
				}
			}
		}
	}

	// the next stop of its line, seen from any distance: it can be past a bend
	if (Car.Line != INDEX_NONE)
	{
		const TArray<float>& Stops = BusLines[Car.Line].Stops;
		const float Door = AlongLine(Car) + FrontDoor;
		while (Stops.IsValidIndex(Car.Served + 1) && Stops[Car.Served + 1] < Door - 150.f)
		{
			++Car.Served; // gone past it
		}
		if (Stops.IsValidIndex(Car.Served + 1))
		{
			const float ToStop = Stops[Car.Served + 1] - Door;
			StopWithin(ToStop - 10.f);
			if (ToStop < 60.f && Car.Speed < 40.f)
			{
				++Car.Served;
				Car.Halt = Random.FRandRange(9.f, 15.f);
			}
		}
	}

	Car.Halt = FMath::Max(0.f, Car.Halt - Dt);
	if (Index == Ridden && Car.Line == INDEX_NONE)
	{
		Car.Halt = FMath::Max(Car.Halt, DoorTime + 1.f); // the end of the line: it waits until the player is out
	}
	if (Car.Halt > 0.f || Car.DoorOpen > 0.f)
	{
		Target = 0.f; // it leaves only with the doors shut
	}
	if (Car.bBus)
	{
		const float Open = FMath::Clamp(Car.DoorOpen + (Car.Halt > DoorTime && Car.Speed < 5.f ? Dt : -Dt) / DoorTime, 0.f, 1.f);
		if (Open != Car.DoorOpen)
		{
			MoveDoors(Car, Open);
		}
	}

	// the cars of the traffic ahead, going more or less the same way
	for (int32 k = 0; k < Cars.Num(); ++k)
	{
		const FTrafficCar& Other = Cars[k];
		if (k == Index || Other.Edge == INDEX_NONE)
		{
			continue;
		}
		const FVector2D To = Other.Middle - Car.P;
		const double Ahead = FVector2D::DotProduct(To, Car.Dir);
		if (Ahead <= 0.0 || Ahead > 3500.0 || FMath::Abs(To.X * Car.Dir.Y - To.Y * Car.Dir.X) > (Car.bBus || Other.bBus ? 210.0 : 170.0))
		{
			continue;
		}
		const double Same = FVector2D::DotProduct(Other.Heading, Car.Dir);
		if (Other.WreckedAt < 0.f && Same < -0.3)
		{
			continue; // coming the other way
		}
		// paths that cross: when each has the other in front, the first of the list goes, or both would wait for ever
		if (Other.WreckedAt < 0.f && Same < 0.8 && k > Index && FVector2D::DotProduct(To * -1.0, Other.Dir) > 0.0 &&
			FMath::Abs(To.X * Other.Dir.Y - To.Y * Other.Dir.X) < 260.0)
		{
			continue;
		}
		StopWithin(float(Ahead) - Front - CarModels::Get(Other.Model).HalfLength - 180.f);
	}
	// everything else: the player, people, trams, wrecks of others
	if (Now >= Car.NextSweep)
	{
		Car.NextSweep = Now + 0.12f + Random.FRandRange(0.f, 0.05f);
		Car.Clear = SweepAhead(Car);
	}
	else
	{
		Car.Clear -= Car.Speed * Dt;
	}
	if (Car.Clear < 1e8f)
	{
		StopWithin(Car.Clear - 200.f);
	}

	Car.Speed = Car.Speed < Target ? FMath::Min(Target, Car.Speed + Acceleration * (Car.bPolice ? 2.f : 1.f) * Dt) : FMath::Max(Target, Car.Speed - Braking * 1.6f * Dt);
	Car.Stuck = Car.Speed < 20.f && Car.Halt <= 0.f ? Car.Stuck + Dt : 0.f;
	if (Car.Stuck > 60.f && Away > 5000.0)
	{
		Spawn(Index, false); // a knot nobody sees
		return;
	}

	Car.S += Car.Speed * Dt;
	if (!Car.bTurning && Car.S >= LaneLength)
	{
		Car.S -= LaneLength;
		Car.bTurning = true;
	}
	if (Car.bTurning)
	{
		const FVector2D C = Corner(B, Edge.Dir, NA, NextEdge.Dir);
		const float Length = CurveLength(B, C, NA);
		if (Car.S < Length)
		{
			const float T = Car.S / Length;
			Car.P = Bezier(B, C, NA, T);
			const FVector2D D = (C - B) * (1 - T) + (NA - C) * T;
			Car.Dir = D.SizeSquared() > 1.0 ? D.GetSafeNormal() : NextEdge.Dir;
		}
		else
		{
			// on the next edge
			if (Node.Holder == Index)
			{
				Node.Holder = INDEX_NONE;
			}
			Car.S -= Length;
			Car.bTurning = false;
			Car.Edge = Car.Next;
			if (Car.Line != INDEX_NONE)
			{
				const TArray<int32>& Steps = BusLines[Car.Line].Steps;
				if (Steps.IsValidIndex(Car.Step + 1) && Steps[Car.Step + 1] == Car.Edge)
				{
					++Car.Step;
				}
				else
				{
					// the line ends here
					Car.Line = INDEX_NONE;
					WriteSign(Car);
				}
			}
			if (Car.Line == INDEX_NONE)
			{
				Car.Served = INDEX_NONE;
			}
			Car.Next = NextOf(Car);
			Car.P = NA + NextEdge.Dir * Car.S;
			Car.Dir = NextEdge.Dir;
		}
	}
	else
	{
		Car.P = A + Edge.Dir * Car.S;
		Car.Dir = Edge.Dir;
	}
	Pose(Car, Dt);
}

void ACityTraffic::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Dt = FMath::Min(DeltaSeconds, 0.1f);
	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = Controller ? Controller->GetPawn() : nullptr;
	const FVector Player = Pawn ? Pawn->GetActorLocation() : FVector::ZeroVector;
	UpdatePolice(Dt, Pawn);
	UpdateSignals(Dt);
	if (const AOnFootPlayer* Person = Cast<AOnFootPlayer>(Pawn); !Person || !Person->IsRiding())
	{
		Ridden = INDEX_NONE;
	}
	ACityWeather* const Weather = FindSystem<ACityWeather>(GetWorld());
	const float Dark = Weather ? Weather->GetNight() : 0.f;
	for (const FTrafficCar& Car : Cars)
	{
		if (Car.Lamp)
		{
			Car.Lamp->SetIntensity(9.f * Dark);
			Car.Lamp->SetVisibility(Dark > 0.05f && Car.Edge != INDEX_NONE && FVector2D::Distance(Car.Middle, FVector2D(Player.X, Player.Y)) < 9000.0);
		}
	}
	for (int32 i = 0; i < Cars.Num(); ++i)
	{
		if (Cars[i].Edge != INDEX_NONE)
		{
			Drive(i, Dt, Player);
		}
		else if ((!Cars[i].bPolice || i - NumCars < PoliceWanted()) && Random.FRand() < Dt)
		{
			Spawn(i, false); // about once a second
		}
	}
}

bool ACityTraffic::TakeCar(const FVector& At, float Reach, FTransform& OutPlace, int32& OutModel, UMaterialInterface*& OutPaint)
{
	int32 Best = INDEX_NONE;
	double BestD = Reach;
	for (int32 i = 0; i < Cars.Num(); ++i)
	{
		const double D = FVector2D::Distance(Cars[i].P, FVector2D(At.X, At.Y));
		if (!Cars[i].bPolice && !Cars[i].bBus && Cars[i].Edge != INDEX_NONE && Cars[i].WreckedAt < 0.f && Cars[i].Speed < 300.f && D < BestD)
		{
			Best = i;
			BestD = D;
		}
	}
	if (Best == INDEX_NONE)
	{
		return false;
	}
	UStaticMeshComponent* Body = Cars[Best].Body;
	OutPlace = FTransform(Body->GetComponentRotation(), Body->GetComponentLocation());
	OutModel = Cars[Best].Model;
	OutPaint = Body->GetMaterial(0);
	Spawn(Best, false); // its place in the traffic goes to another car, out of sight
	AddHeat(1);
	return true;
}

void ACityTraffic::Wreck(int32 Index, const FVector& Velocity)
{
	FTrafficCar& Car = Cars[Index];
	Car.WreckedAt = float(GetWorld()->GetTimeSeconds());
	Release(Index);
	Car.Body->SetSimulatePhysics(true);
	const float Mass = UCarSpecs::Of(Car.Model).Mass;
	Car.Body->SetMassOverrideInKg(NAME_None, Mass > 0.f ? Mass : 1100.f); // 0: a model without a mass of its own
	Car.Body->SetPhysicsLinearVelocity(Velocity);
}

bool ACityTraffic::Strike(UPrimitiveComponent* Which, const FVector& At, const FVector& Push, float Dent, float Damage)
{
	for (int32 i = 0; i < Cars.Num(); ++i)
	{
		FTrafficCar& Car = Cars[i];
		if (Car.Body.Get() != Which)
		{
			continue;
		}
		UCarDents::Blow(Car.Body, At, Push, Dent);
		if (Car.WreckedAt < 0.f)
		{
			Car.Strength -= Damage;
			if (const int32 Level = Car.bPolice ? 2 : 1; Wanted < Level)
			{
				AddHeat(Level);
			}
			if (Car.Strength <= 0.f)
			{
				Wreck(i, FVector(Car.Dir.X, Car.Dir.Y, 0.f) * Car.Speed);
			}
		}
		return true;
	}
	return false;
}

void ACityTraffic::OnCarHit(UPrimitiveComponent* HitComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, FVector NormalImpulse, const FHitResult& Hit)
{
	// only a real blow from a vehicle or another body wrecks the car: not the ground, not a light touch
	if (OtherActor == this || !OtherComp || OtherComp->Mobility != EComponentMobility::Movable)
	{
		return;
	}
	for (int32 i = 0; i < Cars.Num(); ++i)
	{
		FTrafficCar& Car = Cars[i];
		if (Car.Body.Get() != HitComponent)
		{
			continue;
		}
		if (Car.WreckedAt >= 0.f)
		{
			// it no longer drives, but it can be dented again
			const FVector Push = (OtherActor ? OtherActor->GetVelocity() : FVector::ZeroVector) - Car.Body->GetPhysicsLinearVelocity();
			if (Push.Size() > 350.f)
			{
				UCarDents::Blow(Car.Body, Hit.ImpactPoint, Push, float(Push.Size()) * 0.005f);
			}
			return;
		}
		const FVector Mine(Car.Dir.X * Car.Speed, Car.Dir.Y * Car.Speed, 0.f);
		const FVector Push = (OtherActor ? OtherActor->GetVelocity() : FVector::ZeroVector) - Mine;
		if (Push.Size() < 350.f)
		{
			return;
		}
		UCarDents::Blow(Car.Body, Hit.ImpactPoint, Push, float(Push.Size()) * 0.005f); // each takes half of the blow
		if (const APawn* Other = Cast<APawn>(OtherActor); Other && Other->IsPlayerControlled())
		{
			AddHeat(Car.bPolice ? 2 : 1);
		}
		if (!Car.bBus || Push.Size() > 1400.f) // a bus takes more than a knock
		{
			Wreck(i, Mine);
		}
		return;
	}
}
