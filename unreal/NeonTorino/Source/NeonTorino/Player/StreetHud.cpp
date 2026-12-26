#include "StreetHud.h"

#include "City/CityAudio.h"
#include "City/CityWeather.h"
#include "City/SantaRitaData.h"
#include "DeliverySystem.h"
#include "Dom/JsonObject.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Internationalization/Culture.h"
#include "Internationalization/Internationalization.h"
#include "OnFootPlayer.h"
#include "Transit/CityTraffic.h"

void AStreetHud::BeginPlay()
{
	Super::BeginPlay();
	bItalian = FInternationalization::Get().GetCurrentLanguage()->GetTwoLetterISOLanguageName() == TEXT("it");
	FSantaRitaData Data;
	if (!Data.Load(GetWorld()))
	{
		return;
	}
	TArray<FVector2D> Nodes;
	for (const TSharedPtr<FJsonValue>& N : Data.Array(TEXT("roadGraph"), TEXT("nodes")))
	{
		double E = 0, S = 0;
		FSantaRitaData::ReadPoint(N, E, S);
		const FVector W = Data.ToWorld(E, S);
		Nodes.Add(FVector2D(W.X, W.Y));
	}
	TArray<float> Widths;
	for (const TSharedPtr<FJsonValue>& V : Data.Array(TEXT("roadGraph"), TEXT("streets")))
	{
		FString Name, Class;
		if (const TSharedPtr<FJsonObject> Street = V->AsObject())
		{
			Street->TryGetStringField(TEXT("name"), Name);
			Street->TryGetStringField(TEXT("class"), Class);
		}
		Names.Add(Name);
		Widths.Add(Class == TEXT("P") ? 5.f : Class == TEXT("S") || Class == TEXT("T") ? 4.f : 2.5f);
	}
	for (const TSharedPtr<FJsonValue>& V : Data.Array(TEXT("roadGraph"), TEXT("edges")))
	{
		const TArray<TSharedPtr<FJsonValue>>& E = V->AsArray();
		const int32 A = E.Num() > 2 ? int32(E[0]->AsNumber()) : INDEX_NONE, B = E.Num() > 2 ? int32(E[1]->AsNumber()) : INDEX_NONE;
		if (Nodes.IsValidIndex(A) && Nodes.IsValidIndex(B))
		{
			FStreetLine Line;
			Line.A = Nodes[A];
			Line.B = Nodes[B];
			Line.Street = int32(E[2]->AsNumber());
			Line.Width = Widths.IsValidIndex(Line.Street) ? Widths[Line.Street] : 2.5f;
			Lines.Add(Line);
		}
	}
	for (const TSharedPtr<FJsonValue>& T : Data.Array(TEXT("tramTracks")))
	{
		const TArray<FVector2D> P = FSantaRitaData::ReadPolyline(T);
		for (int32 i = 0; i + 1 < P.Num(); ++i)
		{
			const FVector A = Data.ToWorld(P[i].X, P[i].Y), B = Data.ToWorld(P[i + 1].X, P[i + 1].Y);
			FStreetLine Line;
			Line.A = FVector2D(A.X, A.Y);
			Line.B = FVector2D(B.X, B.Y);
			Line.Width = 1.5f;
			Lines.Add(Line);
		}
	}
}

void AStreetHud::DrawHUD()
{
	Super::DrawHUD();
	const APawn* Pawn = GetOwningPawn();
	if (!Canvas || !Pawn)
	{
		return;
	}
	const float Scale = Canvas->ClipY / 1080.f;
	const float R = 130.f * Scale; // pixels
	const FVector2D C(R + 28.f * Scale, Canvas->ClipY - R - 28.f * Scale);
	const FVector At = Pawn->GetActorLocation();
	const FVector2D P(At.X, At.Y);
	const float PixelsPerCm = R / (MapRadius * 100.f);
	// the map turns with the view: what is ahead is up
	FVector Eye;
	FRotator View;
	PlayerOwner->GetPlayerViewPoint(Eye, View);
	const float Yaw = FMath::DegreesToRadians(float(View.Yaw));
	const FVector2D Ahead(FMath::Cos(Yaw), FMath::Sin(Yaw)), Right(-FMath::Sin(Yaw), FMath::Cos(Yaw));
	auto OnMap = [&](const FVector2D& W)
	{
		const FVector2D D = (W - P) * PixelsPerCm;
		return FVector2D(FVector2D::DotProduct(D, Right), -FVector2D::DotProduct(D, Ahead));
	};

	DrawRect(FLinearColor(0.02f, 0.025f, 0.03f, 0.55f), C.X - R, C.Y - R, 2 * R, 2 * R);
	int32 Street = INDEX_NONE;
	double Nearest = 3000.0; // cm: farther than this from every street, no name
	for (const FStreetLine& Line : Lines)
	{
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
	if (!Deliveries)
	{
		if (TActorIterator<ADeliverySystem> It(GetWorld()); It)
		{
			Deliveries = *It;
		}
	}
	if (Deliveries && Deliveries->HasMarker())
	{
		// the marker, kept on the edge of the map when it is farther
		FVector2D D = OnMap(Deliveries->GetMarker());
		const double Far = FMath::Max(FMath::Abs(D.X), FMath::Abs(D.Y));
		if (Far > R - 6.f * Scale)
		{
			D = D * ((R - 6.f * Scale) / Far);
		}
		DrawRect(FLinearColor(1.f, 0.75f, 0.05f), C.X + D.X - 6.f * Scale, C.Y + D.Y - 6.f * Scale, 12.f * Scale, 12.f * Scale);
	}
	// the player: an arrow pointing the way the pawn faces
	const float Turn = FMath::DegreesToRadians(float(Pawn->GetActorRotation().Yaw)) - Yaw;
	const FVector2D N(FMath::Sin(Turn), -FMath::Cos(Turn)), M(-N.Y, N.X);
	const float K = 9.f * Scale;
	const FVector2D Tip = C + N * K * 1.4f, L = C - N * K + M * K * 0.8f, Q = C - N * K - M * K * 0.8f;
	for (const TPair<FVector2D, FVector2D>& Side : {TPair<FVector2D, FVector2D>(Tip, L), TPair<FVector2D, FVector2D>(L, Q), TPair<FVector2D, FVector2D>(Q, Tip)})
	{
		DrawLine(Side.Key.X, Side.Key.Y, Side.Value.X, Side.Value.Y, FLinearColor(0.2f, 0.75f, 1.f), 3.f * Scale);
	}

	UFont* Font = GEngine ? GEngine->GetMediumFont() : nullptr;
	if (Names.IsValidIndex(Street) && !Names[Street].IsEmpty())
	{
		DrawText(Names[Street], FLinearColor::White, C.X + R + 18.f * Scale, C.Y + R - 34.f * Scale, Font, 1.5f * Scale);
	}
	if (Deliveries)
	{
		const float Left = 28.f * Scale;
		DrawText(FString::Printf(TEXT("\u20AC %d"), Deliveries->GetMoney()), FLinearColor(0.55f, 0.95f, 0.5f), Left, 24.f * Scale, Font, 2.f * Scale);
		FString Job;
		const int32 Result = Deliveries->GetLastResult();
		if (Deliveries->IsUnderWay())
		{
			const int32 T = FMath::Max(0, int32(Deliveries->GetTimeLeft()));
			Job = FString::Printf(TEXT("%s %s   %d:%02d   \u20AC %d"), bItalian ? TEXT("Consegna in") : TEXT("Deliver to"), *Deliveries->GetStreet(), T / 60, T % 60, Deliveries->GetReward());
		}
		else if (Result != 0)
		{
			Job = Result > 0 ? FString::Printf(TEXT("%s +\u20AC %d"), bItalian ? TEXT("Consegna fatta!") : TEXT("Delivered!"), Deliveries->GetReward())
							 : FString(bItalian ? TEXT("Troppo tardi") : TEXT("Too late"));
		}
		else if (Deliveries->HasMarker())
		{
			Job = FString::Printf(TEXT("%s %s"), bItalian ? TEXT("C'\u00E8 un pacco da ritirare in") : TEXT("There is a parcel to pick up in"), *Deliveries->GetStreet());
		}
		DrawText(Job, FLinearColor(1.f, 0.85f, 0.35f), Left, 64.f * Scale, Font, 1.4f * Scale);
	}
	if (!Traffic)
	{
		if (TActorIterator<ACityTraffic> It(GetWorld()); It)
		{
			Traffic = *It;
		}
	}
	if (Traffic)
	{
		// wanted level: red squares at the top right, five at most
		const float K2 = 22.f * Scale;
		for (int32 i = 0; i < Traffic->GetWanted(); ++i)
		{
			DrawRect(FLinearColor(0.95f, 0.15f, 0.1f), Canvas->ClipX - 28.f * Scale - (i + 1) * (K2 + 8.f * Scale), 28.f * Scale, K2, K2);
		}
		if (Traffic->GetFine() > 0)
		{
			const FString Text = FString::Printf(TEXT("%s -\u20AC %d"), bItalian ? TEXT("Fermato dalla polizia") : TEXT("Stopped by the police"), Traffic->GetFine());
			DrawText(Text, FLinearColor(1.f, 0.4f, 0.35f), 28.f * Scale, 104.f * Scale, Font, 1.6f * Scale);
		}
	}
	if (!Weather)
	{
		if (TActorIterator<ACityWeather> It(GetWorld()); It)
		{
			Weather = *It;
		}
	}
	if (Weather)
	{
		// the clock, above the map
		const int32 Minutes = int32(Weather->GetHour() * 60.f);
		const FString Clock = FString::Printf(TEXT("%02d:%02d%s"), Minutes / 60, Minutes % 60, !Weather->IsRaining() ? TEXT("") : bItalian ? TEXT("  pioggia") : TEXT("  rain"));
		DrawText(Clock, FLinearColor::White, C.X - R, C.Y - R - 40.f * Scale, Font, 1.7f * Scale);
	}
	if (!Audio)
	{
		if (TActorIterator<ACityAudio> It(GetWorld()); It)
		{
			Audio = *It;
		}
	}
	if (Audio)
	{
		FString Radio = Audio->GetRadioShown();
		if (bItalian && Radio == TEXT("Radio off"))
		{
			Radio = TEXT("Radio spenta");
		}
		DrawText(Radio, FLinearColor(1.f, 0.5f, 0.85f), C.X + R + 18.f * Scale, C.Y + R - 124.f * Scale, Font, 1.5f * Scale);
	}

	const bool bOnFoot = Pawn->IsA(AOnFootPlayer::StaticClass());
	const FString Hint = bOnFoot
		? (bItalian ? TEXT("E: sali sull'auto vicina   Maiusc: corri   Spazio: salta") : TEXT("E: take the nearest car   Shift: run   Space: jump"))
		: (bItalian ? TEXT("E: scendi (da fermo)") : TEXT("E: get out (when stopped)"));
	DrawText(bItalian ? TEXT("T: un'ora avanti   P: pioggia   R: radio   V: suono") : TEXT("T: one hour later   P: rain   R: radio   V: sound"), FLinearColor(1.f, 1.f, 1.f, 0.7f), C.X + R + 18.f * Scale, C.Y + R - 88.f * Scale, Font, 1.0f * Scale);
	DrawText(Hint, FLinearColor(1.f, 1.f, 1.f, 0.7f), C.X + R + 18.f * Scale, C.Y + R - 64.f * Scale, Font, 1.0f * Scale);
}
