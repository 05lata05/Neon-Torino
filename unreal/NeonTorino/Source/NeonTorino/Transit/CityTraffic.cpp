#include "CityTraffic.h"

#include "NeonTorinoPlayerController.h"
#include "City/CityCalendar.h"
#include "City/CityWeather.h"
#include "City/ShopInteriors.h"
#include "CarModels.h"
#include "GttTram.h"
#include "Player/CarDents.h"
#include "Player/CarSpecs.h"
#include "Player/OnFootPlayer.h"
#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInterface.h"
#include "Player/DeliverySystem.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogCityTraffic, Log, All);

namespace
{
	constexpr float LightCycle = 34.f, LightGreen = 14.f; // seconds
	constexpr float CurveSpeed = 480.f;                   // cm/s in the junctions
	constexpr float ChaseSpeed = 1900.f, ChaseCurveSpeed = 750.f; // cm/s, police
	// the browser game's numbers (POLICE in src/config.js)
	constexpr int32 PoliceCars[] = {0, 1, 2, 3, 5, 6};
	constexpr float LoseBase = 7.f, LosePerLevel = 2.5f, BustSeconds = 1.5f;
	constexpr int32 FineBase = 200, FinePerLevel = 150;
	constexpr float WreckTime = 20.f;                     // seconds a wreck stays
	// the bus of art/tools/build_vehicles.py, cm from its pivot
	constexpr float BusDoors[] = {455.f, -5.f, -455.f};   // middle of the double doors, on its right side
	constexpr float BusSide = 127.5f, LeafHinge = 121.4f, LeafWidth = 62.f, DoorBottom = 36.f;
	constexpr int32 Ticket = 2; // euros
	// art/tools/build_bus.py: forward, right, floor (cm), 1 looking forward, -1 back; the driver first
	struct FBusSeat
	{
		float X, Y, Floor, Way, Seat;
	};
	const FBusSeat BusSeats[] = {{441.f, -74.f, 66.f, 1.f, 46.f}, {98.f, -50.f, 36.f, 1.f, 44.f}, {200.f, -95.f, 36.f, -1.f, 44.f}, {175.f, 95.f, 36.f, 1.f, 44.f}, {-138.f, -95.f, 36.f, 1.f, 44.f},
		{-140.f, 50.f, 36.f, 1.f, 44.f}, {-275.f, -50.f, 62.f, 1.f, 44.f}};
	constexpr float DoorTime = 2.f;                       // seconds to open or to close
	constexpr float FrontDoor = 150.f;                    // from the front axle to where the pole should be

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
		if (Class == TEXT("R") || Class == TEXT("T"))
		{
			Street.Width = FMath::Max(Street.Width, 7.5f); // room for the parked cars, which OSM's lanes leave out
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
		Edge.bBus = W >= 7.5f; // the parked cars leave a lane as wide as on the streets of 9 m
		Edge.bBusy = W >= 9.f;
		Edge.Limit = Streets[Street].Limit > 0 ? FMath::Min(CruiseSpeed, Streets[Street].Limit * 0.9f) : CruiseSpeed;
		Edge.Trim = FMath::Min(Edge.Length * 0.35f, 700.f);
		Nodes[Edge.From].Out.Add(Edges.Num());
		Nodes[Edge.To].In.Add(Edges.Num());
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

	FileEdges();
	ReadStops(Data);
	ReadBusLines(Data);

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
			FSignal Signal;
			double Nearest = FMath::Square(2500.0);
			for (int32 i = 0; i < Nodes.Num(); ++i)
			{
				const double D = FVector2D::DistSquared(Nodes[i].P, FVector2D(W.X, W.Y));
				if (Nodes[i].Degree > 2 && D < FMath::Square(2500.0))
				{
					Nodes[i].bLights = true;
					if (D < Nearest)
					{
						Nearest = D;
						Signal.Node = i;
					}
				}
			}
			const TArray<TSharedPtr<FJsonValue>>& Row = L->AsArray();
			if (Row.Num() > 2)
			{
				const double Angle = FMath::DegreesToRadians(Row[2]->AsNumber());
				const FVector Front = Data.ToWorld(E + FMath::Cos(Angle), S + FMath::Sin(Angle)) - W;
				Signal.At = FVector(W.X, W.Y, 5.0); // height of the sidewalks (tools/export_gltf.mjs)
				Signal.Face = FRotator(0.f, Front.Rotation().Yaw, 0.f);
				Signals.Add(Signal);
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
	ReadZebras(Data, Scatter);
	return true;
}

void ACityTraffic::FileEdges()
{
	// a few junctions joined only to each other (pieces of road cut off at the border of the map) get no cars: one would go up and down there
	constexpr int32 FewJunctions = 10;
	TArray<bool> Seen;
	Seen.Init(false, Nodes.Num());
	TArray<int32> Piece;
	int32 Skipped = 0;
	for (int32 First = 0; First < Nodes.Num(); ++First)
	{
		if (Seen[First])
		{
			continue;
		}
		Piece.Reset();
		Piece.Add(First);
		Seen[First] = true;
		for (int32 k = 0; k < Piece.Num(); ++k) // it grows on the way
		{
			const FNode& Node = Nodes[Piece[k]];
			for (const TArray<int32>* Joined : {&Node.Out, &Node.In})
			{
				for (const int32 e : *Joined)
				{
					const int32 Other = Joined == &Node.Out ? Edges[e].To : Edges[e].From;
					if (!Seen[Other])
					{
						Seen[Other] = true;
						Piece.Add(Other);
					}
				}
			}
		}
		for (const int32 n : Piece)
		{
			for (const int32 e : Nodes[n].Out)
			{
				if (Piece.Num() < FewJunctions)
				{
					++Skipped;
					continue;
				}
				const FVector2D Middle = (Edges[e].A + Edges[e].B) / 2;
				Cells.FindOrAdd(FIntPoint(FMath::FloorToInt32(Middle.X / CellSize), FMath::FloorToInt32(Middle.Y / CellSize))).Add(e);
				LongestHalf = FMath::Max(LongestHalf, Edges[e].Length / 2.0);
			}
		}
	}
	UE_LOG(LogCityTraffic, Log, TEXT("Traffic: %d edges cut off from the others, without cars"), Skipped);
}

void ACityTraffic::EdgesNear(const FVector2D& Place, double Reach, TArray<int32>& Out) const
{
	Out.Reset();
	const double Wide = Reach + LongestHalf; // they are filed by their middle
	const FIntPoint Low(FMath::FloorToInt32((Place.X - Wide) / CellSize), FMath::FloorToInt32((Place.Y - Wide) / CellSize));
	const FIntPoint High(FMath::FloorToInt32((Place.X + Wide) / CellSize), FMath::FloorToInt32((Place.Y + Wide) / CellSize));
	for (int32 X = Low.X; X <= High.X; ++X)
	{
		for (int32 Y = Low.Y; Y <= High.Y; ++Y)
		{
			const TArray<int32>* Cell = Cells.Find(FIntPoint(X, Y));
			if (!Cell)
			{
				continue;
			}
			for (const int32 i : *Cell)
			{
				const FEdge& Edge = Edges[i];
				if (FVector2D::DistSquared(FMath::ClosestPointOnSegment2D(Place, Edge.A, Edge.B), Place) < Reach * Reach)
				{
					Out.Add(i);
				}
			}
		}
	}
}

void ACityTraffic::FindWays(int32 Goal)
{
	// Dijkstra from the goal, along the edges the wrong way round
	Way.Init(1e8f, Nodes.Num());
	using FReached = TPair<float, int32>; // cm, junction
	const auto Nearer = [](const FReached& A, const FReached& B) { return A.Key < B.Key; };
	TArray<FReached> Heap;
	Way[Goal] = 0.f;
	Heap.HeapPush(FReached(0.f, Goal), Nearer);
	while (!Heap.IsEmpty())
	{
		FReached Reached;
		Heap.HeapPop(Reached, Nearer);
		if (Reached.Key > Way[Reached.Value])
		{
			continue; // a shorter way was found since
		}
		for (const int32 e : Nodes[Reached.Value].In)
		{
			const float Length = Reached.Key + Edges[e].Length;
			if (Length < Way[Edges[e].From])
			{
				Way[Edges[e].From] = Length;
				Heap.HeapPush(FReached(Length, Edges[e].From), Nearer);
			}
		}
	}
}

void ACityTraffic::ReadZebras(const FSantaRitaData& Data, const FSantaRitaData& Scatter)
{
	if (!Scatter.Root)
	{
		return;
	}
	for (const TSharedPtr<FJsonValue>& V : Scatter.Array(TEXT("zebras")))
	{
		const TArray<TSharedPtr<FJsonValue>>& Row = V->AsArray();
		FZebra& Zebra = Zebras.AddDefaulted_GetRef(); // one for each row: the numbers are those of the file
		if (Row.Num() < 4)
		{
			continue;
		}
		const double E = Row[0]->AsNumber(), S = Row[1]->AsNumber(), Angle = FMath::DegreesToRadians(Row[2]->AsNumber());
		const FVector At = Data.ToWorld(E, S);
		Zebra.P = FVector2D(At);
		Zebra.Dir = FVector2D(Data.ToWorld(E + FMath::Cos(Angle), S + FMath::Sin(Angle)) - At).GetSafeNormal();
		Zebra.Half = float(Row[3]->AsNumber()) * 50.f;
		double Nearest = 3000.0;
		for (FEdge& Edge : Edges)
		{
			const FVector2D To = Zebra.P - Edge.A;
			const double Along = FVector2D::DotProduct(To, Edge.Dir), Aside = FMath::Abs(To.X * Edge.Dir.Y - To.Y * Edge.Dir.X);
			if (Aside > 250.0 || Along < 0.0 || Along > Edge.Length || FMath::Abs(FVector2D::DotProduct(Edge.Dir, Zebra.Dir)) < 0.85)
			{
				continue;
			}
			Edge.Zebras.Emplace(float(Along), Zebras.Num() - 1);
			for (const TPair<int32, double>& End : {TPair<int32, double>(Edge.To, Edge.Length - Along), TPair<int32, double>(Edge.From, Along)})
			{
				if (Nodes[End.Key].bLights && End.Value < Nearest)
				{
					Nearest = End.Value;
					Zebra.Node = End.Key;
				}
			}
		}
	}
	int32 Crossed = 0;
	for (FEdge& Edge : Edges)
	{
		Edge.Zebras.Sort([](const TPair<float, int32>& A, const TPair<float, int32>& B) { return A.Key < B.Key; });
		Crossed += !Edge.Zebras.IsEmpty();
	}
	UE_LOG(LogCityTraffic, Log, TEXT("Traffic: %d zebras on %d edges"), Zebras.Num(), Crossed);
}

void ACityTraffic::Claim(int32 Zebra)
{
	if (Zebras.IsValidIndex(Zebra))
	{
		Zebras[Zebra].ClaimedAt = float(GetWorld()->GetTimeSeconds());
	}
}

bool ACityTraffic::MayCross(int32 Index, float Seconds)
{
	if (!Zebras.IsValidIndex(Index))
	{
		return false;
	}
	const FZebra& Zebra = Zebras[Index];
	if (Zebra.Node != INDEX_NONE && RedFor(Nodes[Zebra.Node], Zebra.Dir) < Seconds)
	{
		return false; // the cars have the green, or soon will
	}
	Claim(Index);
	auto Comes = [&Zebra](const FVector2D& P, const FVector2D& Dir, float Speed, float Front, float Back)
	{
		const FVector2D To = Zebra.P - P;
		const double Ahead = FVector2D::DotProduct(To, Dir), Aside = FMath::Abs(To.X * Dir.Y - To.Y * Dir.X);
		return Aside < Zebra.Half + 150.0 && Ahead > -Back - 170.0 && Ahead - Front < (Speed > 40.f ? 220.0 + Speed * 1.8 : 130.0);
	};
	for (const FTrafficCar& Car : Cars)
	{
		if (Car.Edge != INDEX_NONE && Car.WreckedAt < 0.f)
		{
			const float Half = CarModels::Get(Car.Model).HalfLength;
			if (Comes(Car.Middle, Car.Heading, Car.Speed, Half, Half))
			{
				return false;
			}
		}
	}
	for (TActorIterator<AGttTram> Tram(GetWorld()); Tram; ++Tram)
	{
		if (Tram->Comes(Zebra.P, Zebra.Half))
		{
			return false;
		}
	}
	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	if (const APawn* Pawn = Controller ? Controller->GetPawn() : nullptr)
	{
		const FVector2D V(Pawn->GetVelocity());
		return V.Size() < 250.0 || !Comes(FVector2D(Pawn->GetActorLocation()), V.GetSafeNormal(), float(V.Size()), 250.f, 250.f);
	}
	return true;
}

bool ACityTraffic::OpenDoor(const FVector& Near, FVector& At, FVector& In) const
{
	double Least = 1e12;
	for (const FTrafficCar& Car : Cars)
	{
		if (!Car.bBus || Car.Edge == INDEX_NONE || Car.WreckedAt >= 0.f || Car.DoorOpen < 0.6f || Car.Halt < DoorTime)
		{
			continue; // not when they are about to close
		}
		for (const float X : BusDoors)
		{
			const FVector Door = Car.Body->GetComponentTransform().TransformPositionNoScale(FVector(X, BusSide + 60.f, 0.f));
			if (FVector::DistSquared2D(Door, Near) < Least)
			{
				Least = FVector::DistSquared2D(Door, Near);
				At = Door;
				In = -Car.Body->GetRightVector();
			}
		}
	}
	return Least < 1e12;
}

void ACityTraffic::ReadStops(const FSantaRitaData& Data)
{
	// a bus cannot turn round: ways that end in a narrow street or at the edge of the map are not for it
	for (bool bChanged = true; bChanged;)
	{
		bChanged = false;
		for (FEdge& Edge : Edges)
		{
			if (Edge.bBus && !Nodes[Edge.To].Out.ContainsByPredicate([&](int32 Out) { return Edges[Out].bBus && Edges[Out].To != Edge.From; }))
			{
				Edge.bBus = false;
				bChanged = true;
			}
		}
	}
	int32 Ways = 0, Stops = 0;
	for (const FEdge& Edge : Edges)
	{
		Ways += Edge.bBus;
	}
	for (const TSharedPtr<FJsonValue>& V : Data.Array(TEXT("busStops")))
	{
		const TSharedPtr<FJsonObject>* Stop = nullptr;
		double E = 0, S = 0;
		if (!V->TryGetObject(Stop) || !FSantaRitaData::ReadPoint((*Stop)->TryGetField(TEXT("position")), E, S))
		{
			continue;
		}
		const FVector W = Data.ToWorld(E, S);
		int32 Best = INDEX_NONE;
		double BestSide = 1400.0, BestAlong = 0.0;
		for (int32 i = 0; i < Edges.Num(); ++i)
		{
			const FEdge& Edge = Edges[i];
			const FVector2D To = FVector2D(W.X, W.Y) - Edge.A;
			const double Along = FVector2D::DotProduct(To, Edge.Dir), Side = Edge.Dir.X * To.Y - Edge.Dir.Y * To.X; // positive: on the right
			if (Edge.bBus && Side > 0.0 && Side < BestSide && Along > Edge.Trim + 300.0 && Along < Edge.Length - Edge.Trim)
			{
				Best = i;
				BestSide = Side;
				BestAlong = Along;
			}
		}
		if (Best != INDEX_NONE)
		{
			Edges[Best].Stops.Add(float(BestAlong));
			Edges[Best].bBusy = true;
			++Stops;
		}
	}
	for (FEdge& Edge : Edges)
	{
		Edge.Stops.Sort();
	}
	UE_LOG(LogCityTraffic, Log, TEXT("Traffic: buses can use %d edges of %d, with %d stops"), Ways, Edges.Num(), Stops);
}

void ACityTraffic::ReadBusLines(const FSantaRitaData& Data)
{
	FSantaRitaData File;
	const TSharedPtr<FJsonObject>* Graph = nullptr;
	if (!File.Load(GetWorld(), BusLinesFile, Data.AxisMode) || !File.Root->TryGetObjectField(TEXT("roadGraph"), Graph))
	{
		return;
	}
	double NumNodes = 0, NumEdges = 0;
	(*Graph)->TryGetNumberField(TEXT("nodes"), NumNodes);
	(*Graph)->TryGetNumberField(TEXT("edges"), NumEdges);
	if (int32(NumNodes) != Nodes.Num() || int32(NumEdges) != Data.Array(TEXT("roadGraph"), TEXT("edges")).Num())
	{
		UE_LOG(LogCityTraffic, Warning, TEXT("Traffic: %s is of another road graph, buses wander (run python tools/bus_lines.py)"), *BusLinesFile);
		return;
	}
	TMap<FIntPoint, int32> Between;
	for (int32 i = 0; i < Edges.Num(); ++i)
	{
		Between.FindOrAdd(FIntPoint(Edges[i].From, Edges[i].To), i);
	}
	for (const TSharedPtr<FJsonValue>& V : File.Array(TEXT("lines")))
	{
		const TSharedPtr<FJsonObject>* Object = nullptr;
		const TSharedPtr<FJsonObject>* Hours = nullptr;
		const TArray<TSharedPtr<FJsonValue>>* Path = nullptr;
		const TArray<TSharedPtr<FJsonValue>>* Halts = nullptr;
		if (!V->TryGetObject(Object) || !(*Object)->TryGetArrayField(TEXT("nodes"), Path) || !(*Object)->TryGetArrayField(TEXT("stops"), Halts) ||
			!(*Object)->TryGetObjectField(TEXT("hours"), Hours))
		{
			continue;
		}
		FBusLine BusLine;
		(*Object)->TryGetStringField(TEXT("ref"), BusLine.Number);
		(*Object)->TryGetStringArrayField(TEXT("sign"), BusLine.Terminus);
		float Along = 0.f;
		bool bWhole = Path->Num() > 2;
		for (int32 k = 0; k + 1 < Path->Num() && bWhole; ++k)
		{
			const int32* Edge = Between.Find(FIntPoint(int32((*Path)[k]->AsNumber()), int32((*Path)[k + 1]->AsNumber())));
			bWhole = Edge != nullptr;
			if (Edge)
			{
				BusLine.Steps.Add(*Edge);
				BusLine.Begins.Add(Along);
				Along += Edges[*Edge].Length;
			}
		}
		if (!bWhole)
		{
			UE_LOG(LogCityTraffic, Warning, TEXT("Traffic: the path of bus line %s is broken, left out"), *BusLine.Number);
			continue;
		}
		for (const TSharedPtr<FJsonValue>& H : *Halts)
		{
			double At = 0, Metres = 0;
			if (FSantaRitaData::ReadPoint(H, At, Metres) && BusLine.Begins.IsValidIndex(int32(At)))
			{
				BusLine.Stops.Add(BusLine.Begins[int32(At)] + float(Metres) * 100.f);
				const TArray<TSharedPtr<FJsonValue>>& Row = H->AsArray();
				BusLine.StopNames.Add(Row.Num() > 2 ? Row[2]->AsString() : FString());
			}
		}
		const TCHAR* Kinds[] = {TEXT("weekday"), TEXT("saturday"), TEXT("sunday")};
		for (int32 k = 0; k < 3; ++k)
		{
			BusLine.Hours[k] = FSantaRitaData::ReadPolyline((*Hours)->TryGetField(Kinds[k]));
		}
		BusLines.Add(MoveTemp(BusLine));
	}
	UE_LOG(LogCityTraffic, Log, TEXT("Traffic: %d bus lines and directions"), BusLines.Num());
}

void ACityTraffic::FindRunning(TArray<int32>& Out) const
{
	float Hour = 12.f;
	int32 Today = 0, Yesterday = 0; // kinds of day, as in FBusLine::Hours
	if (const TActorIterator<ACityWeather> Weather(GetWorld()); Weather)
	{
		auto Kind = [](const FCityDay& Day) { return CityCalendar::IsFeast(Day) ? 2 : Day.Weekday == 5 ? 1 : 0; };
		Hour = Weather->GetHour();
		Today = Kind(Weather->GetDay());
		Yesterday = Kind(CityCalendar::Get((Weather->GetDayIndex() + CityCalendar::Days - 1) % CityCalendar::Days));
	}
	for (int32 i = 0; i < BusLines.Num(); ++i)
	{
		auto Within = [&](int32 Kind, float At)
		{
			return BusLines[i].Hours[Kind].ContainsByPredicate([At](const FVector2D& Span) { return At >= Span.X && At < Span.Y; });
		};
		if (Within(Today, Hour) || Within(Yesterday, Hour + 24.f))
		{
			Out.Add(i);
		}
	}
}

int32 ACityTraffic::NextOf(const FTrafficCar& Car)
{
	if (Car.bPolice)
	{
		return ChooseChase(Car.Edge);
	}
	if (Car.Line != INDEX_NONE && BusLines[Car.Line].Steps.IsValidIndex(Car.Step + 1))
	{
		return BusLines[Car.Line].Steps[Car.Step + 1];
	}
	return ChooseNext(Car.Edge, Car.bBus);
}

float ACityTraffic::AlongLine(const FTrafficCar& Car) const
{
	const FEdge& Edge = Edges[Car.Edge];
	const float Begin = BusLines[Car.Line].Begins[Car.Step] + Edge.Trim;
	if (!Car.bTurning || Car.Next == INDEX_NONE)
	{
		return Begin + Car.S;
	}
	// the curve stands for what was cut off the two edges
	const FEdge& NextEdge = Edges[Car.Next];
	FVector2D A, B, NA, NB;
	LaneOf(Car.Edge, Car.Lane, A, B);
	LaneOf(Car.Next, Car.Lane, NA, NB);
	const float Length = CurveLength(B, Corner(B, Edge.Dir, NA, NextEdge.Dir), NA);
	return Begin + Edge.Length - 2.f * Edge.Trim + FMath::Min(1.f, Car.S / Length) * (Edge.Trim + NextEdge.Trim);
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

void ACityTraffic::MakeBusParts(FTrafficCar& Car)
{
	auto Hang = [this, &Car](UStaticMesh* Mesh)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
		C->SetupAttachment(Car.Body);
		C->SetMobility(EComponentMobility::Movable);
		C->SetStaticMesh(Mesh);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		return C;
	};
	if (UStaticMesh* Leaf = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Art/Vehicles/SM_GTT_Bus_Leaf.SM_GTT_Bus_Leaf")))
	{
		for (const float X : BusDoors)
		{
			for (const float Side : {-1.f, 1.f})
			{
				UStaticMeshComponent* C = Hang(Leaf);
				C->SetRelativeLocation(FVector(X + Side * LeafWidth, LeafHinge, DoorBottom)); // on its hinge
				C->SetRelativeScale3D(FVector(-Side, 1.f, 1.f));
				C->RegisterComponent();
				Car.Leaves.Add(C);
			}
		}
	}
	for (const FBusSeat& Seat : BusSeats)
	{
		USceneComponent* C = NewObject<USceneComponent>(this);
		C->SetupAttachment(Car.Body);
		C->SetMobility(EComponentMobility::Movable);
		C->SetRelativeLocationAndRotation(FVector(Seat.X, Seat.Y, Seat.Floor), FRotator(0.f, Seat.Way > 0.f ? 0.f : 180.f, 0.f));
		C->RegisterComponent();
		const int32 Who = Car.Seats.Add(C);
		FWalkingBody& Person = Car.Aboard.AddDefaulted_GetRef();
		if (!Person.Build(this, C, Random.RandRange(0, FWalkingBody::NumLooks - 1), 0.f, Random.RandRange(0, 7)))
		{
			continue; // the models are not imported yet
		}
		Person.Sit(Seat.Seat, 4.f);
		for (const int32 Hand : {FWalkingBody::RightArm, FWalkingBody::LeftArm})
		{
			Person.Reach(Hand, Who == 0 ? 42.f : 34.f, Who == 0 ? 36.f : 40.f); // the wheel; the knees
		}
		TArray<USceneComponent*> Parts;
		C->GetChildrenComponents(true, Parts);
		for (USceneComponent* Part : Parts)
		{
			if (UStaticMeshComponent* Piece = Cast<UStaticMeshComponent>(Part))
			{
				Piece->SetCastShadow(false);
				Piece->SetCullDistance(6000.f);
			}
		}
	}
	Car.Lamp = NewObject<UPointLightComponent>(this);
	Car.Lamp->SetupAttachment(Car.Body);
	Car.Lamp->SetMobility(EComponentMobility::Movable);
	Car.Lamp->SetIntensityUnits(ELightUnits::Candelas);
	Car.Lamp->SetLightColor(FLinearColor(1.f, 0.96f, 0.9f));
	Car.Lamp->SetAttenuationRadius(750.f);
	Car.Lamp->SetSourceLength(500.f);
	Car.Lamp->SetCastShadows(false);
	Car.Lamp->SetRelativeLocationAndRotation(FVector(0.f, 0.f, 215.f), FRotator::ZeroRotator);
	Car.Lamp->SetIntensity(0.f);
	Car.Lamp->RegisterComponent();

	// amber letters on the dark displays of the model, which lean back a little
	UMaterialInterface* Letters = ACityWeather::Letters();
	auto Text = [&](const FVector& At, const FRotator& Turn)
	{
		UTextRenderComponent* C = NewObject<UTextRenderComponent>(this);
		C->SetupAttachment(Car.Body);
		C->SetRelativeLocationAndRotation(At, Turn);
		C->SetHorizontalAlignment(EHTA_Center);
		C->SetVerticalAlignment(EVRTA_TextCenter);
		C->SetTextRenderColor(FColor(255, 140, 20));
		if (Letters)
		{
			C->SetTextMaterial(Letters);
		}
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCastShadow(false);
		C->SetCullDistance(10000.f);
		C->RegisterComponent();
		Car.Sign.Add(C);
	};
	const FRotator Front(3.f, 0.f, 0.f), Back(1.f, 180.f, 0.f);
	Text(FVector(595.f, 54.f, 263.f), Front); // on the left of who looks at it
	Text(FVector(595.f, -21.f, 263.f), Front);
	Text(FVector(595.f, -21.f, 263.f), Front);
	Text(FVector(-600.f, 0.f, 270.f), Back);
}

void ACityTraffic::WriteSign(FTrafficCar& Car)
{
	if (Car.Sign.Num() < 4)
	{
		return;
	}
	auto Write = [](UTextRenderComponent* C, const FString& Words, float Size, float Widest)
	{
		C->SetText(FText::FromString(Words));
		C->SetWorldSize(Size);
		C->SetXScale(1.f);
		const float Width = float(C->GetTextLocalSize().Y);
		if (Width > Widest)
		{
			C->SetXScale(Widest / Width);
		}
	};
	FString Number;
	TArray<FString> Rows;
	if (Car.Line != INDEX_NONE)
	{
		Number = BusLines[Car.Line].Number;
		Rows = BusLines[Car.Line].Terminus;
	}
	else if (!BusLines.IsEmpty())
	{
		Rows.Add(TEXT("FUORI"));
		Rows.Add(TEXT("SERVIZIO"));
	}
	Rows.SetNum(2);
	const bool bTwo = !Rows[1].IsEmpty();
	Write(Car.Sign[0], Number, 24.f, 38.f);
	Write(Car.Sign[1], Rows[0], bTwo ? 12.f : 17.f, 104.f);
	Write(Car.Sign[2], Rows[1], 12.f, 104.f);
	Write(Car.Sign[3], Number, 19.f, 60.f);
	Car.Sign[1]->SetRelativeLocation(FVector(bTwo ? 594.7f : 595.f, -21.f, bTwo ? 269.f : 263.f));
	Car.Sign[2]->SetRelativeLocation(FVector(595.3f, -21.f, 257.f));
}

void ACityTraffic::MoveDoors(FTrafficCar& Car, float Open)
{
	Car.DoorOpen = Open;
	const float Turn = 86.f * FMath::SmoothStep(0.f, 1.f, Open);
	for (int32 k = 0; k < Car.Leaves.Num(); ++k)
	{
		Car.Leaves[k]->SetRelativeRotation(FRotator(0.f, k % 2 ? Turn : -Turn, 0.f)); // inwards
	}
}

void ACityTraffic::FillBus(FTrafficCar& Car)
{
	float Full = 0.55f;
	if (const TActorIterator<ACityWeather> Weather(GetWorld()); Weather)
	{
		const float Hour = Weather->GetHour();
		Full = Hour < 6.5f || Hour > 21.f ? 0.25f : (Hour > 7.f && Hour < 9.f) || (Hour > 17.f && Hour < 19.f) ? 0.9f : 0.55f;
	}
	for (int32 k = 1; k < Car.Seats.Num(); ++k)
	{
		if (Car.Line == INDEX_NONE || Random.FRand() > Full)
		{
			Car.Seats[k]->SetVisibility(false, true);
		}
	}
}

FVector ACityTraffic::FindOpenDoor(const FVector& Near) const
{
	FVector Best = FVector::ZeroVector;
	for (const FTrafficCar& Car : Cars)
	{
		if (!Car.bBus || Car.Edge == INDEX_NONE || Car.WreckedAt >= 0.f || Car.DoorOpen < 0.6f)
		{
			continue;
		}
		for (const float X : BusDoors)
		{
			const FVector At = Car.Body->GetComponentTransform().TransformPositionNoScale(FVector(X, BusSide + 60.f, 0.f));
			if (Best.IsZero() || FVector::DistSquared(At, Near) < FVector::DistSquared(Best, Near))
			{
				Best = At;
			}
		}
	}
	return Best;
}

bool ACityTraffic::Board(AOnFootPlayer* Person)
{
	const FVector At = Person->GetActorLocation(), Door = FindOpenDoor(At);
	if (Door.IsZero() || Person->HasFainted() || FVector::Dist2D(Door, At) > 190.0 || FMath::Abs(Door.Z - At.Z) > 250.0)
	{
		return false;
	}
	for (int32 i = 0; i < Cars.Num(); ++i)
	{
		if (!Cars[i].bBus || Cars[i].Edge == INDEX_NONE || Cars[i].DoorOpen < 0.6f)
		{
			continue;
		}
		const FVector Local = Cars[i].Body->GetComponentTransform().InverseTransformPositionNoScale(Door);
		if (FMath::Abs(Local.X) < 600.0 && FMath::Abs(Local.Y) < 250.0)
		{
			Ridden = i;
			Person->Board(Cars[i].Body, FVector(Local.X, 0.0, DoorBottom), -440.f, 420.f);
			if (TActorIterator<ADeliverySystem> Purse(GetWorld()); Purse)
			{
				Purse->Pay(Ticket);
			}
			return true;
		}
	}
	return false;
}

bool ACityTraffic::Alight(AOnFootPlayer* Person)
{
	if (!Cars.IsValidIndex(Ridden))
	{
		return false;
	}
	FTrafficCar& Car = Cars[Ridden];
	if (Car.DoorOpen < 0.6f && Car.WreckedAt < 0.f)
	{
		return false;
	}
	float Door = BusDoors[0];
	for (const float X : BusDoors)
	{
		Door = FMath::Abs(X - Person->GetPlace().X) < FMath::Abs(Door - Person->GetPlace().X) ? X : Door;
	}
	const FTransform Place = Car.Body->GetComponentTransform();
	Ridden = INDEX_NONE;
	Person->Alight(Place.TransformPositionNoScale(FVector(Door, BusSide + 75.f, 0.f)) + FVector(0.0, 0.0, 125.0), Place.Rotator().Yaw + 90.f);
	return true;
}

FString ACityTraffic::GetNextStop() const
{
	if (!Cars.IsValidIndex(Ridden) || Cars[Ridden].Line == INDEX_NONE)
	{
		return FString();
	}
	const FTrafficCar& Car = Cars[Ridden];
	const TArray<FString>& Names = BusLines[Car.Line].StopNames;
	const int32 Stop = Car.Halt > 0.f || Car.DoorOpen > 0.f ? Car.Served : Car.Served + 1; // while it halts: this one
	return Names.IsValidIndex(Stop) ? Names[Stop] : FString();
}

FString ACityTraffic::GetWords(bool bItalian) const
{
	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	const AOnFootPlayer* Person = Controller ? Cast<AOnFootPlayer>(Controller->GetPawn()) : nullptr;
	if (!Person)
	{
		return FString();
	}
	auto Name = [this](const FTrafficCar& Car) { return Car.Line == INDEX_NONE ? FString() : BusLines[Car.Line].Number + TEXT("  ") + FString::Join(BusLines[Car.Line].Terminus, TEXT(" ")); };
	if (Person->IsRiding() && Cars.IsValidIndex(Ridden))
	{
		const FTrafficCar& Car = Cars[Ridden];
		const FString Stop = GetNextStop();
		FString Words = Car.Line == INDEX_NONE ? FString(bItalian ? TEXT("Capolinea") : TEXT("End of the line")) : Name(Car);
		const bool bOpen = Car.DoorOpen >= 0.6f || Car.WreckedAt >= 0.f;
		if (!Stop.IsEmpty())
		{
			const bool bHere = Car.Halt > 0.f || Car.DoorOpen > 0.f;
			Words += (bHere ? FString(bItalian ? TEXT("  |  Fermata: ") : TEXT("  |  Stop: ")) : FString(bItalian ? TEXT("  |  Prossima fermata: ") : TEXT("  |  Next stop: "))) + Stop;
		}
		return bOpen ? Words + (bItalian ? TEXT("  |  E: scendi") : TEXT("  |  E: get off")) : Words;
	}
	if (Person->IsRiding())
	{
		return FString(); // in a tram
	}
	const FVector At = Person->GetActorLocation(), Door = FindOpenDoor(At);
	if (Door.IsZero() || FVector::Dist2D(Door, At) > 190.0)
	{
		return FString();
	}
	for (const FTrafficCar& Car : Cars)
	{
		if (Car.bBus && Car.DoorOpen >= 0.6f && FVector2D::Distance(Car.Middle, FVector2D(Door.X, Door.Y)) < 700.0)
		{
			return (bItalian ? TEXT("E: sali sul ") : TEXT("E: take the ")) + Name(Car) + FString::Printf(TEXT(" (%d \u20AC)"), Ticket);
		}
	}
	return FString();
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

int32 ACityTraffic::ChooseChase(int32 Index) const
{
	const FEdge& Edge = Edges[Index];
	int32 Best = INDEX_NONE;
	float BestWay = 1e9f;
	for (int32 Out : Nodes[Edge.To].Out)
	{
		// turning round costs 60 m, so that they do not dither
		const float Length = Edges[Out].Length + (Way.IsValidIndex(Edges[Out].To) ? Way[Edges[Out].To] : 0.f) + (Edges[Out].To == Edge.From ? 6000.f : 0.f);
		if (Length < BestWay)
		{
			BestWay = Length;
			Best = Out;
		}
	}
	return Best;
}

int32 ACityTraffic::PoliceWanted() const
{
	return PoliceCars[FMath::Clamp(Wanted, 0, 5)];
}

void ACityTraffic::AddHeat(int32 Level)
{
	if (HeatPause > 0.f)
	{
		return; // one crash is one crash, however many blows it takes
	}
	HeatPause = 2.f;
	Unseen = 0.f;
	Wanted = FMath::Min(5, Wanted < Level ? Level : Wanted + 1);
}

void ACityTraffic::UpdatePolice(float Dt, const APawn* Pawn)
{
	HeatPause = FMath::Max(0.f, HeatPause - Dt);
	FineTime = FMath::Max(0.f, FineTime - Dt);
	if (Wanted == 0 || !Pawn)
	{
		return;
	}
	const FVector At = Pawn->GetActorLocation();
	const FVector2D Player(At.X, At.Y);

	// twice a second: the way to the player from every junction
	NextWays -= Dt;
	if (NextWays <= 0.f)
	{
		NextWays = 0.5f;
		int32 Nearest = 0;
		for (int32 i = 1; i < Nodes.Num(); ++i)
		{
			if (FVector2D::DistSquared(Nodes[i].P, Player) < FVector2D::DistSquared(Nodes[Nearest].P, Player))
			{
				Nearest = i;
			}
		}
		FindWays(Nearest);
	}

	double Closest = 1e9;
	for (const FTrafficCar& Car : Cars)
	{
		if (Car.bPolice && Car.Edge != INDEX_NONE && Car.WreckedAt < 0.f)
		{
			Closest = FMath::Min(Closest, FVector2D::Distance(Car.P, Player));
		}
	}
	FromAbove = FMath::Max(0.f, FromAbove - Dt);
	Unseen = Closest < 7000.0 || FromAbove > 0.f ? 0.f : Unseen + Dt;
	if (Unseen > LoseBase + LosePerLevel * Wanted + 10.f) // 10 s more than in the browser game: the cars start farther away
	{
		Wanted = 0;
		return;
	}
	NearestPolice = float(Closest);
	// from behind the queue that forms at a stopped car they come on foot: it takes longer
	Caught = Closest < 1900.0 && Pawn->GetVelocity().Size() < 150.0 ? Caught + (Closest < 750.0 ? Dt : Dt * 0.35f) : 0.f;
	if (Caught > BustSeconds)
	{
		Fine = FineBase + FinePerLevel * Wanted;
		FineTime = 5.f;
		Caught = 0.f;
		Wanted = 0;
		HeatPause = 5.f;
		for (TActorIterator<ADeliverySystem> It(GetWorld()); It; ++It)
		{
			It->Arrested(Fine);
		}
		// to the nearest station, and out again
		TakenTo.Reset();
		FVector Room, Facing;
		if (const TActorIterator<AShopInteriors> Shops(GetWorld()); Shops)
		{
			TakenTo = Shops->FindService(TEXT("police"), Pawn->GetActorLocation(), Room, Facing);
		}
		if (ANeonTorinoPlayerController* Mind = Cast<ANeonTorinoPlayerController>(Pawn->GetController()); Mind && !TakenTo.IsEmpty())
		{
			Mind->TakenAway(Room, Facing);
		}
	}
}

void ACityTraffic::LaneOf(int32 Index, float Lane, FVector2D& OutStart, FVector2D& OutEnd) const
{
	const FEdge& Edge = Edges[Index];
	const FVector2D Right(-Edge.Dir.Y, Edge.Dir.X); // Unreal: X forward, Y right
	const FVector2D Side = Right * (Edge.Offset + Edge.Spread * Lane);
	OutStart = Edge.A + Edge.Dir * Edge.Trim + Side;
	OutEnd = Edge.B - Edge.Dir * Edge.Trim + Side;
}

void ACityTraffic::MakeSignals()
{
	auto Make = [this](const TCHAR* Material)
	{
		UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this);
		C->SetupAttachment(Root);
		C->SetMobility(EComponentMobility::Movable);
		C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder")));
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCastShadow(false);
		C->SetCullDistances(12000, 15000);
		if (UMaterialInterface* Paint = LoadObject<UMaterialInterface>(nullptr, Material))
		{
			C->SetMaterial(0, Paint);
		}
		C->RegisterComponent();
		return C;
	};
	GreenLamps = Make(TEXT("/Game/Art/Materials/MI_Light_Green.MI_Light_Green"));
	RedLamps = Make(TEXT("/Game/Art/Materials/MI_Light_Red.MI_Light_Red"));
	for (const FSignal& Signal : Signals)
	{
		const FTransform Hidden(Signal.Face, Signal.At, FVector(0.001f));
		GreenLamps->AddInstance(Hidden, true);
		RedLamps->AddInstance(Hidden, true);
	}
}

void ACityTraffic::UpdateSignals(float Dt)
{
	NextSignals -= Dt;
	if (NextSignals > 0.f)
	{
		return;
	}
	NextSignals = 0.25f;
	bool bChanged = false;
	for (int32 i = 0; i < Signals.Num(); ++i)
	{
		FSignal& Signal = Signals[i];
		const FVector Front = Signal.Face.Vector();
		// the cars that see it drive the other way
		const int32 State = Signal.Node != INDEX_NONE && RedLight(Nodes[Signal.Node], FVector2D(-Front.X, -Front.Y)) ? 1 : 0;
		if (State == Signal.State)
		{
			continue;
		}
		Signal.State = State;
		bChanged = true;
		// a disc 21 cm wide in front of the lamp of the model (art/ASSETS.md): the basic cylinder is 1 m wide and tall, lying down
		const FRotator Lying(90.f, Signal.Face.Yaw, 0.f);
		const FVector Shown(0.2f, 0.2f, 0.01f), Hidden(0.001f);
		GreenLamps->UpdateInstanceTransform(i, FTransform(Lying, Signal.At + Front * 29.8f + FVector(0.f, 0.f, 248.9f), State ? Hidden : Shown), true, false, true);
		RedLamps->UpdateInstanceTransform(i, FTransform(Lying, Signal.At + Front * 29.8f + FVector(0.f, 0.f, 304.3f), State ? Shown : Hidden), true, false, true);
	}
	if (bChanged)
	{
		GreenLamps->MarkRenderStateDirty();
		RedLamps->MarkRenderStateDirty();
	}
}

bool ACityTraffic::RedLight(const FNode& Node, const FVector2D& Dir) const
{
	return RedFor(Node, Dir) > 0.f;
}

float ACityTraffic::RedFor(const FNode& Node, const FVector2D& Dir) const
{
	if (!Node.bLights)
	{
		return 0.f;
	}
	const bool bFirst = FMath::Abs(FVector2D::DotProduct(Dir, Node.Axis)) > 0.7;
	const float T = FMath::Fmod(float(GetWorld()->GetTimeSeconds()) + float(Node.Group * 7 % 34), LightCycle);
	const float Mine = bFirst ? T : FMath::Fmod(T + LightCycle / 2, LightCycle);
	return Mine > LightGreen ? LightCycle - Mine : 0.f;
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

bool ACityTraffic::GetNearestPolice(const FVector& From, FVector& Out) const
{
	double Best = MAX_dbl;
	for (const FTrafficCar& Car : Cars)
	{
		if (Wanted > 0 && Car.bPolice && Car.Body && Car.Edge != INDEX_NONE && Car.WreckedAt < 0.f)
		{
			const FVector At = Car.Body->GetComponentLocation();
			if (const double D = FVector::DistSquared(At, From); D < Best)
			{
				Best = D;
				Out = At;
			}
		}
	}
	return Best < MAX_dbl;
}

void ACityTraffic::GetPoliceCars(const FVector& From, int32 Most, TArray<FTransform>& Out) const
{
	Out.Reset();
	for (const FTrafficCar& Car : Cars)
	{
		if (Wanted > 0 && Car.bPolice && Car.Body && Car.Edge != INDEX_NONE && Car.WreckedAt < 0.f)
		{
			Out.Emplace(Car.Body->GetComponentRotation(), Car.Body->GetComponentLocation());
		}
	}
	Out.Sort([&From](const FTransform& A, const FTransform& B) { return FVector::DistSquared(A.GetLocation(), From) < FVector::DistSquared(B.GetLocation(), From); });
	Out.SetNum(FMath::Min(Out.Num(), Most));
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
	const TActorIterator<ACityWeather> Weather(GetWorld());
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
