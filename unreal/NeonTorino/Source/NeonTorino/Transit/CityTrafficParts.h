// What the files of ACityTraffic share; nobody else includes it. The class is in CityTraffic.h, its functions in:
//   CityTraffic.cpp        the cars: where they appear, how they drive, crashes
//   CityTrafficRoads.cpp   the graph of the roads, read and searched
//   CityTrafficLights.cpp  traffic lights and zebras
//   CityTrafficBuses.cpp   buses: lines, stops, doors, passengers
//   CityTrafficPolice.cpp  wanted level, chase, arrest
#pragma once

#include "CityTraffic.h"

DECLARE_LOG_CATEGORY_EXTERN(LogCityTraffic, Log, All);

namespace CityTrafficParts
{
	// the last cars of ACityTraffic::Cars are police: how many for each wanted level
	constexpr int32 PoliceCars[] = {0, 1, 2, 3, 5, 6};
	constexpr float DoorTime = 2.f;                       // seconds to open or to close

	// where the lane being left and the lane being taken meet (the corner of the curve)
	inline FVector2D Corner(const FVector2D& A, const FVector2D& DA, const FVector2D& B, const FVector2D& DB)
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

	inline float CurveLength(const FVector2D& A, const FVector2D& C, const FVector2D& B)
	{
		return FMath::Max(50.f, float((FVector2D::Distance(A, B) + FVector2D::Distance(A, C) + FVector2D::Distance(C, B)) / 2));
	}
}
