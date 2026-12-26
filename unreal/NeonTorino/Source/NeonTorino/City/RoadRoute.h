// The way by road between two points of Santa Rita, on the road graph of santa_rita_data.json (OpenStreetMap), one-way
// streets included. Used by the jobs (Player/DeliverySystem), for times and prices, and by the map (Player/StreetHud), which draws it.
#pragma once

#include "CoreMinimal.h"

class UWorld;

struct FRoadRoute
{
	bool Load(UWorld* World);

	// the points to drive through, From and To included; empty when there is no way. OutLength in cm
	TArray<FVector2D> Find(const FVector2D& From, const FVector2D& To, float* OutLength = nullptr) const;

private:
	struct FEdge
	{
		int32 From = 0, To = 0;
		float Length = 0.f;
	};
	TArray<FVector2D> Nodes;
	TArray<FEdge> Edges;
	TArray<TArray<int32>> Out; // edges leaving each node

	// the nearest edge and where on it, 0..1
	int32 Nearest(const FVector2D& P, double& T) const;
};
