#include "CityTraffic.h"

#include "AssetRegistry/AssetRegistryModule.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceConstant.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogCityTraffic, Log, All);

namespace
{
	// wheel positions of art/ASSETS.md, A6
	const FTrafficModel Models[] = {
		{TEXT("SM_Car_Hatchback_Body"), 124.f, -124.f, 72.5f, 30.f, 198.f},
		{TEXT("SM_Car_City_Tall_Body"), 117.f, -115.f, 68.5f, 29.f, 183.f},
		{TEXT("SM_Car_SUV_Body"), 132.f, -130.f, 79.f, 33.5f, 210.f},
	};
	constexpr int32 NumModels = UE_ARRAY_COUNT(Models);
	constexpr float LightCycle = 34.f, LightGreen = 14.f; // seconds
	constexpr float CurveSpeed = 480.f;                   // cm/s in the junctions
	constexpr float WreckTime = 20.f;                     // seconds a wreck stays

	FVector2D Bezier(const FVector2D& A, const FVector2D& C, const FVector2D& B, float T)
	{
		return A * ((1 - T) * (1 - T)) + C * (2 * T * (1 - T)) + B * (T * T);
	}

	// where the lane being left and the lane being taken meet (the corner of the curve)
	FVector2D Corner(const FVector2D& A, const FVector2D& DA, const FVector2D& B, const FVector2D& DB)
	{
		const double Det = DA.X * DB.Y - DA.Y * DB.X;
		if (FMath::Abs(Det) > 0.2)
		{
			const FVector2D AB = B - A;
			const double T = (AB.X * DB.Y - AB.Y * DB.X) / Det;
			if (T > 0 && T < 4000)
			{
				return A + DA * T;
			}
		}
		return (A + B) / 2;
	}

	float CurveLength(const FVector2D& A, const FVector2D& C, const FVector2D& B)
	{
		return FMath::Max(50.f, float((FVector2D::Distance(A, B) + FVector2D::Distance(A, C) + FVector2D::Distance(C, B)) / 2));
	}
}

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
	Cars.SetNum(NumCars);
	int32 Placed = 0;
	for (int32 i = 0; i < Cars.Num(); ++i)
	{
		Cars[i].Model = Random.RandRange(0, NumModels - 1);
		MakeCar(Cars[i]);
		Placed += Spawn(i, true);
	}
	UE_LOG(LogCityTraffic, Log, TEXT("Traffic: %d cars on %d edges and %d junctions, %s"), Placed, Edges.Num(), Nodes.Num(),
		BodyMeshes.Contains(nullptr) ? TEXT("some models missing (boxes)") : TEXT("art models in use"));
}

bool ACityTraffic::ReadRoads()
{
	FSantaRitaData Data;
	if (!Data.Load(GetWorld(), DataFile))
	{
		return false;
	}
	for (const TSharedPtr<FJsonValue>& N : Data.Array(TEXT("roadGraph"), TEXT("nodes")))
	{
		double E = 0, S = 0;
		FSantaRitaData::ReadPoint(N, E, S);
		const FVector W = Data.ToWorld(E, S);
		FNode Node;
		Node.P = FVector2D(W.X, W.Y);
		Nodes.Add(Node);
	}
	struct FStreet
	{
		float Width = 7.5f, Limit = 0.f;
		bool bOneWay = false;
	};
	TArray<FStreet> Streets;
	for (const TSharedPtr<FJsonValue>& V : Data.Array(TEXT("roadGraph"), TEXT("streets")))
	{
		// carriageway width, the same rule as tools/export_gltf.mjs (metres)
		const TSharedPtr<FJsonObject> Object = V->AsObject();
		FString Class = TEXT("R");
		double Lanes = 0, OneWay = 0, Limit = 0;
		if (Object.IsValid())
		{
			Object->TryGetStringField(TEXT("class"), Class);
			Object->TryGetNumberField(TEXT("lanes"), Lanes);
			Object->TryGetNumberField(TEXT("oneway"), OneWay);
			Object->TryGetNumberField(TEXT("maxSpeedKmh"), Limit);
		}
		const float Base = Class == TEXT("P") ? 15.f : Class == TEXT("S") ? 11.f : Class == TEXT("T") ? 9.f : Class == TEXT("V") ? 5.f : 7.5f;
		FStreet Street;
		Street.bOneWay = OneWay != 0;
		Street.Width = Base;
		if (Lanes > 0 && Class != TEXT("V"))
		{
			Street.Width = FMath::Min(18.f, FMath::Max(Base * 0.6f, float(Lanes) * 3.3f + 1.5f));
		}
		else if (Class == TEXT("R") && Street.bOneWay)
		{
			Street.Width = 6.f;
		}
		Street.Limit = float(Limit) * 27.78f; // km/h -> cm/s
		Streets.Add(Street);
	}
	for (const TSharedPtr<FJsonValue>& V : Data.Array(TEXT("roadGraph"), TEXT("edges")))
	{
		const TArray<TSharedPtr<FJsonValue>>& E = V->AsArray();
		if (E.Num() < 3)
		{
			continue;
		}
		FEdge Edge;
		Edge.From = int32(E[0]->AsNumber());
		Edge.To = int32(E[1]->AsNumber());
		const int32 Street = int32(E[2]->AsNumber());
		if (Edge.From == Edge.To || !Nodes.IsValidIndex(Edge.From) || !Nodes.IsValidIndex(Edge.To) || !Streets.IsValidIndex(Street))
		{
			continue;
		}
		Edge.A = Nodes[Edge.From].P;
		Edge.B = Nodes[Edge.To].P;
		Edge.Length = float(FVector2D::Distance(Edge.A, Edge.B));
		Edge.Dir = (Edge.B - Edge.A) / FMath::Max(1.f, Edge.Length);
		const float W = Streets[Street].Width;
		// what the parked cars leave free on each side of the axis (tools/street_scene.py)
		const float Usable = FMath::Max(1.f, W / 2 - (W >= 9.f ? 2.1f : 1.3f)) * 100.f;
		if (!Streets[Street].bOneWay)
		{
			Edge.Offset = FMath::Clamp(Usable / 2, 100.f, 350.f);
		}
		else if (Usable > 300.f)
		{
			Edge.Spread = Usable / 2;
		}
		Edge.Limit = Streets[Street].Limit > 0 ? FMath::Min(CruiseSpeed, Streets[Street].Limit * 0.9f) : CruiseSpeed;
		Edge.Trim = FMath::Min(Edge.Length * 0.35f, 700.f);
		Nodes[Edge.From].Out.Add(Edges.Num());
		Edges.Add(Edge);
	}
	if (Edges.IsEmpty())
	{
		UE_LOG(LogCityTraffic, Warning, TEXT("Traffic: no roads in %s"), *DataFile);
		return false;
	}
	TArray<TSet<int32>> Neighbours;
	Neighbours.SetNum(Nodes.Num());
	for (const FEdge& Edge : Edges)
	{
		Neighbours[Edge.From].Add(Edge.To);
		Neighbours[Edge.To].Add(Edge.From);
	}
	for (int32 i = 0; i < Nodes.Num(); ++i)
	{
		Nodes[i].Degree = Neighbours[i].Num();
		if (!Nodes[i].Out.IsEmpty())
		{
			Nodes[i].Axis = Edges[Nodes[i].Out[0]].Dir;
		}
	}

	// junctions with traffic lights: the ones within 25 m of a light of the street scene
	FSantaRitaData Scatter;
	const TSharedPtr<FJsonObject>* Instances = nullptr;
	const TArray<TSharedPtr<FJsonValue>>* Lights = nullptr;
	if (Scatter.Load(GetWorld(), ScatterFile, Data.AxisMode) && Scatter.Root->TryGetObjectField(TEXT("instances"), Instances) &&
		(*Instances)->TryGetArrayField(TEXT("SM_TrafficLight_Turin"), Lights))
	{
		for (const TSharedPtr<FJsonValue>& L : *Lights)
		{
			double E = 0, S = 0;
			if (!FSantaRitaData::ReadPoint(L, E, S))
			{
				continue;
			}
			const FVector W = Data.ToWorld(E, S);
			for (FNode& Node : Nodes)
			{
				if (Node.Degree > 2 && FVector2D::DistSquared(Node.P, FVector2D(W.X, W.Y)) < FMath::Square(2500.0))
				{
					Node.bLights = true;
				}
			}
		}
	}

	// a large junction is several nodes: one rhythm and one axis for all of them, or cars get stuck in the middle
	for (int32 i = 0; i < Nodes.Num(); ++i)
	{
		if (!Nodes[i].bLights)
		{
			continue;
		}
		Nodes[i].Group = i;
		for (int32 k = 0; k < i; ++k)
		{
			if (Nodes[k].bLights && FVector2D::DistSquared(Nodes[k].P, Nodes[i].P) < FMath::Square(4500.0))
			{
				Nodes[i].Group = Nodes[k].Group;
				Nodes[i].Axis = Nodes[Nodes[k].Group].Axis;
				break;
			}
		}
	}

	// height of the asphalt: the same everywhere in Santa Rita, read once in the middle of the first edge
	FHitResult Hit;
	const FVector2D M = (Edges[0].A + Edges[0].B) / 2;
	if (GetWorld()->LineTraceSingleByObjectType(Hit, FVector(M.X, M.Y, 200.f), FVector(M.X, M.Y, -500.f), FCollisionObjectQueryParams(ECC_WorldStatic)))
	{
		RoadZ = FMath::Clamp(float(Hit.ImpactPoint.Z), 0.f, 30.f);
	}
	return true;
}

void ACityTraffic::FindArt()
{
	IAssetRegistry& Registry = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry")).Get();
	FARFilter Filter;
	Filter.PackagePaths.Add(TEXT("/Game/Art"));
	Filter.bRecursivePaths = true;
	Filter.ClassPaths.Add(UStaticMesh::StaticClass()->GetClassPathName());
	Filter.ClassPaths.Add(UMaterialInstanceConstant::StaticClass()->GetClassPathName());
	Registry.ScanPathsSynchronous({TEXT("/Game/Art")});
	TArray<FAssetData> Assets;
	Registry.GetAssets(Filter, Assets);
	auto Find = [&Assets](const TCHAR* Name) -> UObject*
	{
		const FAssetData* Asset = Assets.FindByPredicate([Name](const FAssetData& A) { return A.AssetName == FName(Name); });
		return Asset ? Asset->GetSoftObjectPath().TryLoad() : nullptr;
	};
	for (const FTrafficModel& Model : Models)
	{
		BodyMeshes.Add(Cast<UStaticMesh>(Find(Model.Body)));
	}
	WheelMesh = Cast<UStaticMesh>(Find(TEXT("SM_Car_Wheel")));
	for (const TCHAR* Name : {TEXT("MI_Paint_White"), TEXT("MI_Paint_Silver"), TEXT("MI_Paint_Black"), TEXT("MI_Paint_Blue"), TEXT("MI_Paint_Red"), TEXT("MI_Paint_Teal")})
	{
		if (UMaterialInterface* Paint = Cast<UMaterialInterface>(Find(Name)))
		{
			Paints.Add(Paint);
		}
	}
}

void ACityTraffic::MakeCar(FTrafficCar& Car)
{
	const FTrafficModel& Model = Models[Car.Model];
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
	else if (!Paints.IsEmpty())
	{
		Car.Body->SetMaterial(0, Paints[Random.RandRange(0, Paints.Num() - 1)]); // the paint is the first slot
	}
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
}

int32 ACityTraffic::ChooseNext(int32 Index)
{
	const FEdge& Edge = Edges[Index];
	const FNode& Node = Nodes[Edge.To];
	TArray<int32, TInlineAllocator<8>> Options;
	for (int32 Out : Node.Out)
	{
		if (Edges[Out].To != Edge.From)
		{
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

bool ACityTraffic::RedLight(const FNode& Node, const FVector2D& Dir) const
{
	if (!Node.bLights)
	{
		return false;
	}
	const bool bFirst = FMath::Abs(FVector2D::DotProduct(Dir, Node.Axis)) > 0.7;
	const float T = FMath::Fmod(float(GetWorld()->GetTimeSeconds()) + float(Node.Group * 7 % 34), LightCycle);
	const float Mine = bFirst ? T : FMath::Fmod(T + LightCycle / 2, LightCycle);
	return Mine > LightGreen;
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
	for (int32 Try = 0; Try < 60; ++Try)
	{
		const int32 E = Random.RandRange(0, Edges.Num() - 1);
		if (Edges[E].Length < 1500.f)
		{
			continue;
		}
		FVector2D A, B;
		const float Lane = Random.RandRange(0, 1) ? 1.f : -1.f;
		LaneOf(E, Lane, A, B);
		const float Length = float(FVector2D::Distance(A, B));
		const float S = Random.FRandRange(0.f, Length * 0.8f);
		const FVector2D P = A + Edges[E].Dir * S;
		const double D = FVector2D::Distance(P, Player);
		if (D > DespawnDistance * 0.92 || D < (bAnywhere ? 3000.0 : SpawnDistance))
		{
			continue;
		}
		// in front of the camera only when far away
		if (!bAnywhere && D < DespawnDistance * 0.7 && FVector2D::DotProduct((P - Player).GetSafeNormal(), Look) > 0.3)
		{
			continue;
		}
		if (Cars.ContainsByPredicate([&](const FTrafficCar& Other)
			{ return &Other != &Car && Other.Edge != INDEX_NONE && FVector2D::DistSquared(Other.P, P) < FMath::Square(1400.0); }))
		{
			continue;
		}
		Release(Index);
		Car.Body->SetSimulatePhysics(false);
		Car.Edge = E;
		Car.Next = ChooseNext(E);
		Car.Lane = Lane;
		Car.bTurning = false;
		Car.S = S;
		Car.Speed = Edges[E].Limit * 0.7f;
		Car.Clear = 1e9f;
		Car.Stuck = 0.f;
		Car.WreckedAt = -1.f;
		Car.P = P;
		Car.Dir = Edges[E].Dir;
		Car.Body->SetVisibility(true, true);
		Car.Body->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		Pose(Car, 0.f);
		return true;
	}
	// no place found now: parked out of sight until the next try
	Release(Index);
	Car.Edge = INDEX_NONE;
	Car.Body->SetSimulatePhysics(false);
	Car.Body->SetVisibility(false, true);
	Car.Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	return false;
}

float ACityTraffic::SweepAhead(const FTrafficCar& Car) const
{
	const float Reach = 600.f + Car.Speed * 2.f;
	const FVector Dir(Car.Dir.X, Car.Dir.Y, 0.f);
	const FVector Start = FVector(Car.P.X, Car.P.Y, RoadZ + 80.f) + Dir * (Models[Car.Model].HalfLength + 40.f);
	FCollisionObjectQueryParams Objects;
	Objects.AddObjectTypesToQuery(ECC_Pawn);
	Objects.AddObjectTypesToQuery(ECC_Vehicle);
	Objects.AddObjectTypesToQuery(ECC_PhysicsBody);
	Objects.AddObjectTypesToQuery(ECC_WorldDynamic);
	// the traffic's own cars are handled by the gap rule in Drive
	FCollisionQueryParams Params(SCENE_QUERY_STAT(TrafficAhead), false, this);
	FHitResult Hit;
	if (GetWorld()->SweepSingleByObjectType(Hit, Start, Start + Dir * Reach, Dir.ToOrientationQuat(), Objects,
			FCollisionShape::MakeBox(FVector(20.f, 95.f, 50.f)), Params))
	{
		return Hit.Distance;
	}
	return 1e9f;
}

void ACityTraffic::Pose(FTrafficCar& Car, float Dt)
{
	const float Yaw = FMath::RadiansToDegrees(FMath::Atan2(float(Car.Dir.Y), float(Car.Dir.X)));
	const bool bModel = BodyMeshes[Car.Model] != nullptr;
	const FVector At(Car.P.X, Car.P.Y, RoadZ + (bModel ? 0.f : 75.f)); // the models have their pivot on the ground
	const float Before = float(Car.Body->GetComponentRotation().Yaw);
	Car.Body->SetWorldLocationAndRotation(At, FRotator(0.f, Yaw, 0.f), false, nullptr, ETeleportType::None);
	const FTrafficModel& Model = Models[Car.Model];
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
		Car.P = FVector2D(At.X, At.Y);
		if (Now - Car.WreckedAt > WreckTime && Away > 4000.0)
		{
			Spawn(Index, false);
		}
		return;
	}
	if (Away > DespawnDistance || Car.Next == INDEX_NONE)
	{
		Spawn(Index, false);
		return;
	}

	FVector2D A, B, NA, NB;
	LaneOf(Car.Edge, Car.Lane, A, B);
	LaneOf(Car.Next, Car.Lane, NA, NB);
	const FEdge& Edge = Edges[Car.Edge];
	const FEdge& NextEdge = Edges[Car.Next];
	FNode& Node = Nodes[Edge.To];
	const float LaneLength = FMath::Max(1.f, float(FVector2D::Distance(A, B)));
	const float HalfLength = Models[Car.Model].HalfLength;
	const float Bend = float(FVector2D::DotProduct(Edge.Dir, NextEdge.Dir));

	float Target = Car.bTurning ? (Bend > 0.9f ? Edge.Limit : CurveSpeed) : Edge.Limit;
	auto StopWithin = [this, &Target](float Distance)
	{
		Target = FMath::Min(Target, Distance <= 0.f ? 0.f : FMath::Sqrt(2.f * Braking * 0.7f * Distance));
	};

	if (!Car.bTurning)
	{
		const float ToEnd = LaneLength - Car.S;
		if (Bend < 0.9f)
		{
			// slow down for the bend
			Target = FMath::Min(Target, FMath::Sqrt(CurveSpeed * CurveSpeed + 2.f * Braking * 0.5f * FMath::Max(0.f, ToEnd)));
		}
		const float ToLine = ToEnd - HalfLength;
		if (Node.Degree > 2 && ToLine < 2500.f)
		{
			if (Node.bLights)
			{
				// a car too close to stop goes through
				// and so does one already inside the junction
				if (Nodes[Edge.From].Group != Node.Group && RedLight(Node, Edge.Dir) && ToLine > -100.f && Car.Speed * Car.Speed / (2.f * Braking) < ToLine + 150.f)
				{
					StopWithin(ToLine);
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

	// the cars of the traffic ahead, going more or less the same way
	for (int32 k = 0; k < Cars.Num(); ++k)
	{
		const FTrafficCar& Other = Cars[k];
		if (k == Index || Other.Edge == INDEX_NONE)
		{
			continue;
		}
		const FVector2D To = Other.P - Car.P;
		const double Ahead = FVector2D::DotProduct(To, Car.Dir);
		if (Ahead <= 0.0 || Ahead > 3500.0 || FMath::Abs(To.X * Car.Dir.Y - To.Y * Car.Dir.X) > 170.0)
		{
			continue;
		}
		const double Same = FVector2D::DotProduct(Other.Dir, Car.Dir);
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
		StopWithin(float(Ahead) - HalfLength - Models[Other.Model].HalfLength - 180.f);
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

	Car.Speed = Car.Speed < Target ? FMath::Min(Target, Car.Speed + Acceleration * Dt) : FMath::Max(Target, Car.Speed - Braking * 1.6f * Dt);
	Car.Stuck = Car.Speed < 20.f ? Car.Stuck + Dt : 0.f;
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
			Car.Next = ChooseNext(Car.Edge);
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
	for (int32 i = 0; i < Cars.Num(); ++i)
	{
		if (Cars[i].Edge != INDEX_NONE)
		{
			Drive(i, Dt, Player);
		}
		else if (Random.FRand() < Dt)
		{
			Spawn(i, false); // about once a second
		}
	}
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
		if (Car.Body != HitComponent || Car.WreckedAt >= 0.f)
		{
			continue;
		}
		const FVector Mine(Car.Dir.X * Car.Speed, Car.Dir.Y * Car.Speed, 0.f);
		if ((OtherActor ? OtherActor->GetVelocity() - Mine : -Mine).Size() < 350.f)
		{
			return;
		}
		Car.WreckedAt = float(GetWorld()->GetTimeSeconds());
		Release(i);
		Car.Body->SetSimulatePhysics(true);
		Car.Body->SetMassOverrideInKg(NAME_None, 1100.f);
		Car.Body->SetPhysicsLinearVelocity(Mine);
		return;
	}
}
