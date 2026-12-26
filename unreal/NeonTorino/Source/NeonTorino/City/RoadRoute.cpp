#include "RoadRoute.h"

#include "SantaRitaData.h"
#include "Algo/Reverse.h"
#include "Dom/JsonValue.h"

bool FRoadRoute::Load(UWorld* World)
{
	FSantaRitaData Data;
	if (!Data.Load(World))
	{
		return false;
	}
	for (const TSharedPtr<FJsonValue>& N : Data.Array(TEXT("roadGraph"), TEXT("nodes")))
	{
		double E = 0, S = 0;
		FSantaRitaData::ReadPoint(N, E, S);
		const FVector W = Data.ToWorld(E, S);
		Nodes.Add(FVector2D(W.X, W.Y));
	}
	Out.SetNum(Nodes.Num());
	for (const TSharedPtr<FJsonValue>& V : Data.Array(TEXT("roadGraph"), TEXT("edges"))) // both directions are listed, when allowed
	{
		const TArray<TSharedPtr<FJsonValue>>& E = V->AsArray();
		FEdge Edge;
		Edge.From = E.Num() > 1 ? int32(E[0]->AsNumber()) : INDEX_NONE;
		Edge.To = E.Num() > 1 ? int32(E[1]->AsNumber()) : INDEX_NONE;
		if (Edge.From != Edge.To && Nodes.IsValidIndex(Edge.From) && Nodes.IsValidIndex(Edge.To))
		{
			Edge.Length = float(FVector2D::Distance(Nodes[Edge.From], Nodes[Edge.To]));
			Out[Edge.From].Add(Edges.Add(Edge));
		}
	}
	return !Edges.IsEmpty();
}

int32 FRoadRoute::Nearest(const FVector2D& P, double& T) const
{
	int32 Best = INDEX_NONE;
	double Least = TNumericLimits<double>::Max();
	for (int32 i = 0; i < Edges.Num(); ++i)
	{
		const FVector2D A = Nodes[Edges[i].From], AB = Nodes[Edges[i].To] - A;
		const double U = FMath::Clamp(FVector2D::DotProduct(P - A, AB) / FMath::Max(1.0, AB.SizeSquared()), 0.0, 1.0);
		const double D = FVector2D::DistSquared(P, A + AB * U);
		if (D < Least)
		{
			Least = D;
			Best = i;
			T = U;
		}
	}
	return Best;
}

TArray<FVector2D> FRoadRoute::Find(const FVector2D& From, const FVector2D& To, float* OutLength) const
{
	TArray<FVector2D> Way;
	double T0 = 0, T1 = 0;
	const int32 First = Nearest(From, T0), Last = Nearest(To, T1);
	if (First == INDEX_NONE || Last == INDEX_NONE)
	{
		return Way;
	}
	auto SameRoad = [&](int32 A, int32 B)
	{
		return A == B || (Edges[A].From == Edges[B].To && Edges[A].To == Edges[B].From);
	};
	if (SameRoad(First, Last))
	{
		Way = {From, To};
	}
	else
	{
		// Dijkstra from both ends of the first road (the other end only if one can drive there)
		TArray<float> Cost;
		TArray<int32> Came;
		Cost.Init(TNumericLimits<float>::Max(), Nodes.Num());
		Came.Init(INDEX_NONE, Nodes.Num());
		using FStep = TPair<float, int32>;
		TArray<FStep> Heap;
		auto Less = [](const FStep& A, const FStep& B) { return A.Key < B.Key; };
		auto Reach = [&](int32 Node, float C, int32 By)
		{
			if (C < Cost[Node])
			{
				Cost[Node] = C;
				Came[Node] = By;
				Heap.HeapPush(FStep(C, Node), Less);
			}
		};
		auto TwoWay = [&](int32 E)
		{
			return Out[Edges[E].To].ContainsByPredicate([&](int32 O) { return Edges[O].To == Edges[E].From; });
		};
		Reach(Edges[First].To, float(1.0 - T0) * Edges[First].Length, INDEX_NONE);
		if (TwoWay(First))
		{
			Reach(Edges[First].From, float(T0) * Edges[First].Length, INDEX_NONE);
		}
		while (!Heap.IsEmpty())
		{
			FStep Step;
			Heap.HeapPop(Step, Less);
			if (Step.Key > Cost[Step.Value])
			{
				continue;
			}
			for (const int32 E : Out[Step.Value])
			{
				Reach(Edges[E].To, Step.Key + Edges[E].Length, Step.Value);
			}
		}
		float A = Cost[Edges[Last].From], B = Cost[Edges[Last].To];
		A = A < TNumericLimits<float>::Max() ? A + float(T1) * Edges[Last].Length : A;
		B = B < TNumericLimits<float>::Max() && TwoWay(Last) ? B + float(1.0 - T1) * Edges[Last].Length : TNumericLimits<float>::Max();
		if (FMath::Min(A, B) == TNumericLimits<float>::Max())
		{
			return Way;
		}
		Way.Add(To);
		for (int32 N = A <= B ? Edges[Last].From : Edges[Last].To; N != INDEX_NONE; N = Came[N])
		{
			Way.Add(Nodes[N]);
		}
		Way.Add(From);
		Algo::Reverse(Way);
	}
	if (OutLength)
	{
		*OutLength = 0.f;
		for (int32 i = 0; i + 1 < Way.Num(); ++i)
		{
			*OutLength += float(FVector2D::Distance(Way[i], Way[i + 1]));
		}
	}
	return Way;
}
