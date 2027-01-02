#include "StreetHud.h"

#include "City/Texts.h"
#include "City/CityAudio.h"
#include "City/CityWeather.h"
#include "City/CityData.h"
#include "DeliverySystem.h"
#include "CarGarage.h"
#include "CityActivities.h"
#include "PropertySystem.h"
#include "Racket.h"
#include "Transit/PoliceHelicopter.h"
#include "Dom/JsonObject.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "NeonTorinoPlayerController.h"
#include "OnFootPlayer.h"
#include "Transit/CityTraffic.h"
#include "Weaponry.h"
#include "City/CitySystems.h"

void AStreetHud::BeginPlay()
{
	Super::BeginPlay();
	FCityData Data;
	if (!Data.Load(GetWorld()))
	{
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
		const TArray<FVector2D> P = FCityData::ReadPolyline(T);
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
	FileLines();
}

void AStreetHud::DrawHUD()
{
	Super::DrawHUD();
	const APawn* Pawn = GetOwningPawn();
	if (!Canvas || !Pawn)
	{
		return;
	}
	bItalian = FGameMenu::IsItalian();
	if (const ANeonTorinoPlayerController* Player = Cast<ANeonTorinoPlayerController>(PlayerOwner); Player && Player->GetMenu().IsOpen())
	{
		Player->GetMenu().Draw(this, Canvas->ClipX, Canvas->ClipY);
		return;
	}
	FindSystems();
	FFrame Frame;
	Frame.Pawn = Pawn;
	Frame.Font = GEngine ? GEngine->GetMediumFont() : nullptr;
	Frame.Scale = Canvas->ClipY / 1080.f;
	Frame.R = 130.f * Frame.Scale;
	Frame.C = FVector2D(Frame.R + 28.f * Frame.Scale, Canvas->ClipY - Frame.R - 28.f * Frame.Scale);
	Frame.P = FVector2D(Pawn->GetActorLocation());
	Frame.PixelsPerCm = Frame.R / (MapRadius * 100.f);
	// the map turns with the view: what is ahead is up
	FVector Eye;
	FRotator View;
	PlayerOwner->GetPlayerViewPoint(Eye, View);
	Frame.Yaw = FMath::DegreesToRadians(float(View.Yaw));
	Frame.Ahead = FVector2D(FMath::Cos(Frame.Yaw), FMath::Sin(Frame.Yaw));
	Frame.Right = FVector2D(-FMath::Sin(Frame.Yaw), FMath::Cos(Frame.Yaw));
	DrawMap(Frame);
	DrawJob(Frame);
	DrawPlaces(Frame);
	DrawGains(Frame);
	DrawPlayer(Frame);
	DrawPolice(Frame);
	DrawClock(Frame);
}

void AStreetHud::FindSystems()
{
	Deliveries = FindSystem<ADeliverySystem>(GetWorld());
	Properties = FindSystem<APropertySystem>(GetWorld());
	Racket = FindSystem<ARacket>(GetWorld());
	Garage = FindSystem<ACarGarage>(GetWorld());
	Weapons = FindSystem<AWeaponry>(GetWorld());
	Activities = FindSystem<ACityActivities>(GetWorld());
	Traffic = FindSystem<ACityTraffic>(GetWorld());
	Helicopter = FindSystem<APoliceHelicopter>(GetWorld());
	Weather = FindSystem<ACityWeather>(GetWorld());
	Audio = FindSystem<ACityAudio>(GetWorld());
}

void AStreetHud::Write(const FString& Words, FLinearColor Colour, float X, float Y, UFont* Font, float Size)
{
	// a dark edge: the streets behind can be as bright as the letters
	const float D = FMath::Max(1.f, 0.9f * Size);
	const FLinearColor Dark(0.f, 0.f, 0.f, 0.75f * Colour.A);
	for (const FVector2D& Way : {FVector2D(D, D), FVector2D(-D, D), FVector2D(D, -D), FVector2D(-D, -D)})
	{
		DrawText(Words, Dark, X + float(Way.X), Y + float(Way.Y), Font, Size);
	}
	DrawText(Words, Colour, X, Y, Font, Size);
}

void AStreetHud::DrawClock(FFrame& Frame)
{
	const APawn* const Pawn = Frame.Pawn;
	const float Scale = Frame.Scale;
	const float R = Frame.R; // pixels
	const FVector2D C = Frame.C;
	UFont* const Font = Frame.Font;
	if (Weather)
	{
		// the clock, above the map
		const int32 Minutes = int32(Weather->GetHour() * 60.f);
		const FString Clock = FString::Printf(TEXT("%02d:%02d%s"), Minutes / 60, Minutes % 60, !Weather->IsRaining() ? TEXT("") : Weather->IsSnowing() ? Texts::Snow(bItalian) : Texts::Rain(bItalian));
		Write(FString::Printf(TEXT("%s   %d\u00B0"), *CityCalendar::Name(Weather->GetDay(), bItalian), FMath::RoundToInt(Weather->GetTemperature())), FLinearColor(0.85f, 0.9f, 1.f),
			C.X - R, C.Y - R - 66.f * Scale, Font, 1.25f * Scale);
		Write(Clock, FLinearColor::White, C.X - R, C.Y - R - 40.f * Scale, Font, 1.7f * Scale);
	}
	if (Audio)
	{
		FString Radio = Audio->GetRadioShown();
		if (bItalian && Radio == TEXT("Radio off"))
		{
			Radio = TEXT("Radio spenta");
		}
		Write(Radio, FLinearColor(1.f, 0.5f, 0.85f), C.X + R + 18.f * Scale, C.Y + R - 124.f * Scale, Font, 1.5f * Scale);
	}

	const bool bOnFoot = Pawn->IsA(AOnFootPlayer::StaticClass());
	const FString Hint = bOnFoot
		? Texts::KeysOnFoot(bItalian)
		: Texts::KeysInCar(bItalian);
	Write(Texts::KeysAlways(bItalian), FLinearColor(1.f, 1.f, 1.f, 0.7f), C.X + R + 18.f * Scale, C.Y + R - 88.f * Scale, Font, 1.0f * Scale);
	Write(Hint, FLinearColor(1.f, 1.f, 1.f, 0.7f), C.X + R + 18.f * Scale, C.Y + R - 64.f * Scale, Font, 1.0f * Scale);
}
