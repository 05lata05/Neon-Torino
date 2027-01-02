#include "CityTrafficParts.h"

#include "Dom/JsonObject.h"
#include "Engine/World.h"

bool ACityTraffic::ReadRoads()
{
	FCityData Data;
	if (!Data.Load(GetWorld(), DataFile))
	{
		return false;
	}
	for (const TSharedPtr<FJsonValue>& N : Data.Array(TEXT("roadGraph"), TEXT("nodes")))
	{
		double E = 0, S = 0;
		FCityData::ReadPoint(N, E, S);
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
	FCityData Scatter;
	const TSharedPtr<FJsonObject>* Instances = nullptr;
	const TArray<TSharedPtr<FJsonValue>>* Lights = nullptr;
	if (Scatter.Load(GetWorld(), ScatterFile, Data.AxisMode) && Scatter.Root->TryGetObjectField(TEXT("instances"), Instances) &&
		(*Instances)->TryGetArrayField(TEXT("SM_TrafficLight_Turin"), Lights))
	{
		for (const TSharedPtr<FJsonValue>& L : *Lights)
		{
			double E = 0, S = 0;
			if (!FCityData::ReadPoint(L, E, S))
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
