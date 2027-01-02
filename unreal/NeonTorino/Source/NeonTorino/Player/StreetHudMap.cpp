#include "StreetHud.h"

#include "DeliverySystem.h"
#include "CarGarage.h"
#include "PropertySystem.h"
#include "Racket.h"
#include "RaceRivals.h"
#include "Engine/Font.h"
#include "GameFramework/Pawn.h"
#include "Weaponry.h"

FVector2D AStreetHud::FFrame::OnMap(const FVector2D& W) const
{
	const FVector2D D = (W - P) * PixelsPerCm;
	return FVector2D(FVector2D::DotProduct(D, Right), -FVector2D::DotProduct(D, Ahead));
}

void AStreetHud::FileLines()
{
	for (int32 i = 0; i < Lines.Num(); ++i)
	{
		const FVector2D A = Lines[i].A / LineCell, B = Lines[i].B / LineCell;
		for (int32 X = FMath::FloorToInt(FMath::Min(A.X, B.X)); X <= FMath::FloorToInt(FMath::Max(A.X, B.X)); ++X)
		{
			for (int32 Y = FMath::FloorToInt(FMath::Min(A.Y, B.Y)); Y <= FMath::FloorToInt(FMath::Max(A.Y, B.Y)); ++Y)
			{
				LineCells.FindOrAdd(FIntPoint(X, Y)).Add(i);
			}
		}
	}
}

void AStreetHud::FindNearLines(const FVector2D& P)
{
	constexpr double Step = 2000.0; // cm the player can move before choosing again
	const double Reach = MapRadius * 100.0 * UE_DOUBLE_SQRT_2 + Step; // to the corners of the map, whichever way it is turned
	if (Reach == NearReach && FVector2D::Distance(P, NearAt) < Step)
	{
		return;
	}
	NearAt = P;
	NearReach = Reach;
	TSet<int32> Some; // a long line is in several squares
	for (int32 X = FMath::FloorToInt((P.X - Reach) / LineCell); X <= FMath::FloorToInt((P.X + Reach) / LineCell); ++X)
	{
		for (int32 Y = FMath::FloorToInt((P.Y - Reach) / LineCell); Y <= FMath::FloorToInt((P.Y + Reach) / LineCell); ++Y)
		{
			if (const TArray<int32>* Here = LineCells.Find(FIntPoint(X, Y)))
			{
				Some.Append(*Here);
			}
		}
	}
	NearLines = Some.Array();
	NearLines.Sort(); // drawn in the same order as ever
}

void AStreetHud::DrawMap(FFrame& Frame)
{
	const APawn* const Pawn = Frame.Pawn;
	const float Scale = Frame.Scale;
	const float R = Frame.R; // pixels
	const FVector2D C = Frame.C;
	const FVector2D P = Frame.P;
	UFont* const Font = Frame.Font;
	auto OnMap = [&](const FVector2D& W) { return Frame.OnMap(W); };
	DrawRect(FLinearColor(0.02f, 0.025f, 0.03f, 0.55f), C.X - R, C.Y - R, 2 * R, 2 * R);
	int32 Street = INDEX_NONE;
	double Nearest = 3000.0; // cm: farther than this from every street, no name
	FindNearLines(P);
	for (const int32 Index : NearLines)
	{
		const FStreetLine& Line = Lines[Index];
		if (Line.Street != INDEX_NONE)
		{
			const FVector2D AB = Line.B - Line.A;
			const double T = FMath::Clamp(FVector2D::DotProduct(P - Line.A, AB) / FMath::Max(1.0, AB.SizeSquared()), 0.0, 1.0);
			const double D = FVector2D::Distance(P, Line.A + AB * T);
			if (D < Nearest)
			{
				Nearest = D;
				Street = Line.Street;
			}
		}
		// the part of the line inside the square (Liang-Barsky)
		const FVector2D A = OnMap(Line.A), B = OnMap(Line.B), D = B - A;
		double T0 = 0, T1 = 1;
		bool bIn = true;
		const double Den[4] = {-D.X, D.X, -D.Y, D.Y}, Num[4] = {A.X + R, R - A.X, A.Y + R, R - A.Y};
		for (int32 i = 0; i < 4 && bIn; ++i)
		{
			if (FMath::Abs(Den[i]) < 1e-9)
			{
				bIn = Num[i] >= 0;
			}
			else if (Den[i] < 0)
			{
				T0 = FMath::Max(T0, Num[i] / Den[i]);
			}
			else
			{
				T1 = FMath::Min(T1, Num[i] / Den[i]);
			}
		}
		if (bIn && T0 < T1)
		{
			const FVector2D U = C + A + D * T0, V = C + A + D * T1;
			DrawLine(U.X, U.Y, V.X, V.Y, Line.Street == INDEX_NONE ? FLinearColor(0.95f, 0.8f, 0.1f) : FLinearColor(0.75f, 0.77f, 0.8f), Line.Width * Scale);
		}
	}
	if (Deliveries)
	{
		// the way to the next place, inside the map
		const FLinearColor Mine = ADeliverySystem::ColourOf(Deliveries->GetJob());
		const TArray<FVector2D>& Way = Deliveries->GetWay();
		for (int32 i = 0; i + 1 < Way.Num() && Deliveries->IsUnderWay(); ++i)
		{
			const FVector2D A = OnMap(i == 0 ? P : Way[i]), B = OnMap(Way[i + 1]);
			const int32 Pieces = FMath::Clamp(int32(FVector2D::Distance(A, B) / (6.f * Scale)), 1, 60);
			for (int32 k = 0; k < Pieces; ++k)
			{
				const FVector2D U = A + (B - A) * (double(k) / Pieces), V = A + (B - A) * (double(k + 1) / Pieces);
				if (FMath::Max(FMath::Max(FMath::Abs(U.X), FMath::Abs(U.Y)), FMath::Max(FMath::Abs(V.X), FMath::Abs(V.Y))) < R)
				{
					DrawLine(C.X + U.X, C.Y + U.Y, C.X + V.X, C.Y + V.Y, FLinearColor(0.75f, 0.25f, 1.f), 5.f * Scale);
				}
			}
		}
		// a marker, kept on the edge of the map when it is farther
		auto Mark = [&](const FVector2D& W, const FLinearColor& Colour)
		{
			FVector2D D = OnMap(W);
			const double Far = FMath::Max(FMath::Abs(D.X), FMath::Abs(D.Y));
			if (Far > R - 7.f * Scale)
			{
				D = D * ((R - 7.f * Scale) / Far);
			}
			DrawRect(FLinearColor::Black, C.X + D.X - 8.f * Scale, C.Y + D.Y - 8.f * Scale, 16.f * Scale, 16.f * Scale);
			DrawRect(Colour, C.X + D.X - 6.f * Scale, C.Y + D.Y - 6.f * Scale, 12.f * Scale, 12.f * Scale);
		};
		if (Properties)
		{
			for (const FBusiness& One : Properties->GetAll())
			{
				if (const FVector2D D = OnMap(One.P); FMath::Max(FMath::Abs(D.X), FMath::Abs(D.Y)) < R - 6.f * Scale) // only the near ones
				{
					DrawRect(One.bMine ? FLinearColor(1.f, 0.62f, 0.05f) : FLinearColor(0.15f, 0.45f, 1.f), C.X + D.X - 4.f * Scale, C.Y + D.Y - 4.f * Scale, 8.f * Scale, 8.f * Scale);
				}
			}
		}
		if (Racket && Racket->IsOn() && FMath::Fmod(GetWorld()->GetTimeSeconds(), 0.8f) < 0.55f)
		{
			// blinking, at the edge of the map when it is far
			FVector2D D = OnMap(Racket->GetPlace());
			if (const double Far = FMath::Max(FMath::Abs(D.X), FMath::Abs(D.Y)); Far > R - 7.f * Scale)
			{
				D = D * ((R - 7.f * Scale) / Far);
			}
			DrawRect(FLinearColor(1.f, 0.1f, 0.05f), C.X + D.X - 6.f * Scale, C.Y + D.Y - 6.f * Scale, 12.f * Scale, 12.f * Scale);
		}
		if (Garage)
		{
			if (const FVector2D D = OnMap(Garage->GetPlace()); FMath::Max(FMath::Abs(D.X), FMath::Abs(D.Y)) < R - 6.f * Scale)
			{
				DrawRect(ACarGarage::Colour(), C.X + D.X - 5.f * Scale, C.Y + D.Y - 5.f * Scale, 10.f * Scale, 10.f * Scale);
			}
		}
		if (Weapons)
		{
			if (const FVector2D D = OnMap(FVector2D(Weapons->GetShop())); FMath::Max(FMath::Abs(D.X), FMath::Abs(D.Y)) < R - 6.f * Scale)
			{
				DrawRect(AWeaponry::Colour(), C.X + D.X - 5.f * Scale, C.Y + D.Y - 5.f * Scale, 10.f * Scale, 10.f * Scale);
			}
		}
		if (IsValid(Deliveries->GetRivals()))
		{
			for (const FRaceRival& Car : Deliveries->GetRivals()->GetAll())
			{
				const FVector2D D = OnMap(FVector2D(Car.Body->GetComponentLocation()));
				if (FMath::Max(FMath::Abs(D.X), FMath::Abs(D.Y)) < R - 5.f * Scale)
				{
					DrawRect(FLinearColor(1.f, 0.35f, 0.3f), C.X + D.X - 3.f * Scale, C.Y + D.Y - 3.f * Scale, 6.f * Scale, 6.f * Scale);
				}
			}
		}
		if (Deliveries->IsMechanicThere())
		{
			Mark(Deliveries->GetMechanic(), ADeliverySystem::MechanicColour());
		}
		if (Deliveries->IsUnderWay())
		{
			Mark(Deliveries->GetMarker(), Mine);
		}
		else
		{
			for (const EJob Kind : {EJob::Heist, EJob::Race, EJob::Taxi, EJob::Parcel})
			{
				if (Deliveries->GetOffer(Kind).bThere)
				{
					Mark(Deliveries->GetOffer(Kind).P, ADeliverySystem::ColourOf(Kind));
				}
			}
		}
	}
	// the player: an arrow pointing the way the pawn faces
	const float Turn = FMath::DegreesToRadians(float(Pawn->GetActorRotation().Yaw)) - Frame.Yaw;
	const FVector2D N(FMath::Sin(Turn), -FMath::Cos(Turn)), M(-N.Y, N.X);
	const float K = 9.f * Scale;
	const FVector2D Tip = C + N * K * 1.4f, L = C - N * K + M * K * 0.8f, Q = C - N * K - M * K * 0.8f;
	for (const TPair<FVector2D, FVector2D>& Side : {TPair<FVector2D, FVector2D>(Tip, L), TPair<FVector2D, FVector2D>(L, Q), TPair<FVector2D, FVector2D>(Q, Tip)})
	{
		DrawLine(Side.Key.X, Side.Key.Y, Side.Value.X, Side.Value.Y, FLinearColor(0.2f, 0.75f, 1.f), 3.f * Scale);
	}

	if (Names.IsValidIndex(Street) && !Names[Street].IsEmpty())
	{
		Write(Names[Street], FLinearColor::White, C.X + R + 18.f * Scale, C.Y + R - 34.f * Scale, Font, 1.5f * Scale);
	}
}
