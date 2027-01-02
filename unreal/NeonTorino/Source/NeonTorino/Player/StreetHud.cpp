#include "StreetHud.h"

#include "City/CityPeople.h"
#include "City/CityGroups.h"
#include "City/RoomPeople.h"
#include "City/CityAudio.h"
#include "City/CityWeather.h"
#include "CarHandling.h"
#include "City/SantaRitaData.h"
#include "DeliverySystem.h"
#include "CarGarage.h"
#include "City/ShopInteriors.h"
#include "CityActivities.h"
#include "PropertySystem.h"
#include "Racket.h"
#include "Transit/PoliceHelicopter.h"
#include "RaceRivals.h"
#include "RoofTrack.h"
#include "StuntRamps.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "NeonTorinoPlayerController.h"
#include "NeonTorinoPawn.h"
#include "OnFootPlayer.h"
#include "Transit/CityTraffic.h"
#include "Transit/TramNetwork.h"
#include "Weaponry.h"

void AStreetHud::BeginPlay()
{
	Super::BeginPlay();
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
		if (!Properties)
		{
			if (TActorIterator<APropertySystem> It(GetWorld()); It)
			{
				Properties = *It;
			}
		}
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
		if (!Racket)
		{
			if (TActorIterator<ARacket> It(GetWorld()); It)
			{
				Racket = *It;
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
		if (!Garage)
		{
			if (TActorIterator<ACarGarage> It(GetWorld()); It)
			{
				Garage = *It;
			}
		}
		if (Garage)
		{
			if (const FVector2D D = OnMap(Garage->GetPlace()); FMath::Max(FMath::Abs(D.X), FMath::Abs(D.Y)) < R - 6.f * Scale)
			{
				DrawRect(ACarGarage::Colour(), C.X + D.X - 5.f * Scale, C.Y + D.Y - 5.f * Scale, 10.f * Scale, 10.f * Scale);
			}
		}
		if (!Weapons)
		{
			if (TActorIterator<AWeaponry> It(GetWorld()); It)
			{
				Weapons = *It;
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
		Write(Names[Street], FLinearColor::White, C.X + R + 18.f * Scale, C.Y + R - 34.f * Scale, Font, 1.5f * Scale);
	}
	if (Deliveries)
	{
		const float Left = 28.f * Scale;
		Write(FString::Printf(TEXT("\u20AC %d"), Deliveries->GetMoney()), FLinearColor(0.55f, 0.95f, 0.5f), Left, 24.f * Scale, Font, 2.f * Scale);
		const int32 Result = Deliveries->GetLastResult();
		const EJob Kind = Deliveries->GetJob();
		float Row = 64.f;
		auto Say = [&](const FString& Text, const FLinearColor& Colour)
		{
			float Wide = 0.f, Tall = 0.f;
			GetTextSize(Text, Wide, Tall, Font, 1.4f * Scale);
			DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.45f), Left - 8.f * Scale, (Row - 3.f) * Scale, Wide + 16.f * Scale, 30.f * Scale);
			Write(Text, Colour, Left, Row * Scale, Font, 1.4f * Scale);
			Row += 32.f;
		};
		const TCHAR* const Medals[] = {bItalian ? TEXT("quarto") : TEXT("fourth"), bItalian ? TEXT("terzo") : TEXT("third"), bItalian ? TEXT("secondo") : TEXT("second"), bItalian ? TEXT("primo") : TEXT("first")};
		const TCHAR* const Medal = Medals[FMath::Clamp(Deliveries->GetMedal(), 0, 3)];
		if (Deliveries->IsUnderWay())
		{
			const int32 T = FMath::Max(0, int32(Deliveries->GetTimeLeft())), Since = int32(Deliveries->GetTime());
			const FLinearColor Colour = ADeliverySystem::ColourOf(Kind);
			if (Kind == EJob::Race)
			{
				Say(FString::Printf(TEXT("%s %d/%d   %d:%02d   %s \u20AC %d"), bItalian ? TEXT("Corsa, tappa") : TEXT("Race, gate"), Deliveries->GetGate() + 1, Deliveries->GetNumGates(), Since / 60, Since % 60, Medal, Deliveries->GetReward()), Colour);
			}
			else if (Kind == EJob::Heist)
			{
				const bool bHome = Deliveries->GetGate() == 3;
				const FString What = Deliveries->IsFollowed() ? FString(bItalian ? TEXT("Semina la polizia, poi torna al covo") : TEXT("Lose the police, then come back to the hideout"))
					: bHome										 ? FString::Printf(TEXT("%s %s"), bItalian ? TEXT("Semina la polizia e vai al covo in") : TEXT("Lose the police and get to the hideout in"), *Deliveries->GetStreet())
																 : FString::Printf(TEXT("%s %d/3 %s %s"), bItalian ? TEXT("Cassa") : TEXT("Crate"), Deliveries->GetGate() + 1, TEXT("in"), *Deliveries->GetStreet());
				Say(FString::Printf(TEXT("%s   %d:%02d   \u20AC %d"), *What, T / 60, T % 60, Deliveries->GetReward()), Colour);
			}
			else
			{
				const TCHAR* const What = Kind == EJob::Taxi ? (bItalian ? TEXT("Porta il passeggero in") : TEXT("Take the passenger to")) : (bItalian ? TEXT("Consegna in") : TEXT("Deliver to"));
				Say(FString::Printf(TEXT("%s %s   %d:%02d   \u20AC %d"), What, *Deliveries->GetStreet(), T / 60, T % 60, Deliveries->GetReward()), Colour);
			}
		}
		else if (Result != 0)
		{
			const FString Done = Kind == EJob::Heist ? FString(bItalian ? TEXT("Colpo riuscito!") : TEXT("The heist is done!"))
				: Kind == EJob::Race ? FString::Printf(TEXT("%s: %s"), bItalian ? TEXT("Corsa finita") : TEXT("Race over"), Medal)
				: Kind == EJob::Taxi				 ? FString(bItalian ? TEXT("Passeggero arrivato!") : TEXT("Passenger there!"))
													 : FString(bItalian ? TEXT("Consegna fatta!") : TEXT("Delivered!"));
			Say(Result > 0 ? FString::Printf(TEXT("%s  +\u20AC %d"), *Done, Deliveries->GetReward()) : Kind == EJob::Race && Deliveries->GetTimeLeft() > 0.f ? FString(bItalian ? TEXT("Quarto: niente premio") : TEXT("Fourth: no prize"))
				: Kind == EJob::Heist && Deliveries->GetTimeLeft() > 0.f ? FString(bItalian ? TEXT("Colpo fallito: ti hanno preso") : TEXT("Heist over: they caught you"))
				: FString(bItalian ? TEXT("Troppo tardi") : TEXT("Too late")), FLinearColor(1.f, 0.85f, 0.35f));
		}
		else
		{
			const TPair<EJob, const TCHAR*> Offers[] = {{EJob::Parcel, bItalian ? TEXT("Pacco da ritirare in") : TEXT("Parcel to pick up in")},
				{EJob::Taxi, bItalian ? TEXT("Cliente per un passaggio in") : TEXT("Passenger waiting in")}, {EJob::Race, bItalian ? TEXT("Corsa da") : TEXT("Race from")},
				{EJob::Heist, bItalian ? TEXT("Un colpo: ti aspettano in") : TEXT("A heist: they wait for you in")}};
			for (const TPair<EJob, const TCHAR*>& Offer : Offers)
			{
				if (Deliveries->GetOffer(Offer.Key).bThere)
				{
					Say(FString::Printf(TEXT("%s %s"), Offer.Value, *Deliveries->GetOffer(Offer.Key).Street), ADeliverySystem::ColourOf(Offer.Key));
				}
			}
		}
		if (Properties && Properties->GetAll().IsValidIndex(Properties->GetHere()))
		{
			const FBusiness& One = Properties->GetAll()[Properties->GetHere()];
			const TCHAR* const Name = bItalian ? *One.Italian : *One.English;
			const FLinearColor Blue(0.45f, 0.7f, 1.f), Gold(1.f, 0.75f, 0.25f);
			if (One.bMine)
			{
				Say(FString::Printf(TEXT("%s: %s"), Name, bItalian ? TEXT("tuo") : TEXT("yours")), Gold);
			}
			else
			{
				Say(FString::Printf(TEXT("%s   \u20AC %d   (+\u20AC %d %s)"), Name, One.Price, Properties->PerMinute(One), bItalian ? TEXT("al minuto") : TEXT("a minute")), Blue);
				Say(Properties->IsTooDear() ? (bItalian ? TEXT("Non hai abbastanza soldi") : TEXT("Not enough money")) : (bItalian ? TEXT("B: compra") : TEXT("B: buy")), Blue);
			}
		}
		if (!Activities)
		{
			if (TActorIterator<ACityActivities> It(GetWorld()); It)
			{
				Activities = *It;
			}
		}
		if (Activities)
		{
			if (const FString Words = Activities->GetWords(bItalian); !Words.IsEmpty())
			{
				Say(Words, FLinearColor(0.35f, 1.f, 0.8f));
			}
			if (float Mark = 0.f, From = 0.f, To = 0.f; Activities->GetAim(Mark, From, To))
			{
				const float Wide = 420.f * Scale, High = 22.f * Scale, X0 = (Canvas->ClipX - Wide) * 0.5f, Y0 = Canvas->ClipY * 0.8f;
				DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.65f), X0 - 4.f * Scale, Y0 - 4.f * Scale, Wide + 8.f * Scale, High + 8.f * Scale);
				DrawRect(FLinearColor(0.1f, 0.75f, 0.3f), X0 + Wide * From, Y0, Wide * (To - From), High);
				DrawRect(FLinearColor::White, X0 + Wide * Mark - 3.f * Scale, Y0 - 8.f * Scale, 6.f * Scale, High + 16.f * Scale);
			}
		}
		if (TActorIterator<AShopInteriors> Shops(GetWorld()); Shops)
		{
			if (const FString Words = Shops->GetWords(bItalian); !Words.IsEmpty())
			{
				Say(Words, FLinearColor(0.35f, 1.f, 0.8f));
			}
		}
		if (TActorIterator<ACityPeople> Someone(GetWorld()); Someone)
		{
			if (const FString Words = Someone->GetWords(bItalian); !Words.IsEmpty())
			{
				Say(Words, FLinearColor(1.f, 0.95f, 0.75f));
			}
		}
		if (TActorIterator<ACityTraffic> Buses(GetWorld()); Buses)
		{
			if (const FString Words = Buses->GetWords(bItalian); !Words.IsEmpty())
			{
				Say(Words, FLinearColor(1.f, 0.8f, 0.25f));
			}
		}
		if (TActorIterator<ATramNetwork> Trams(GetWorld()); Trams)
		{
			if (const FString Words = Trams->GetWords(bItalian); !Words.IsEmpty())
			{
				Say(Words, FLinearColor(1.f, 0.8f, 0.25f));
			}
		}
		if (TActorIterator<ACityGroups> Group(GetWorld()); Group)
		{
			if (const FString Words = Group->GetWords(bItalian); !Words.IsEmpty())
			{
				Say(Words, FLinearColor(1.f, 0.95f, 0.75f));
			}
		}
		if (TActorIterator<ARoomPeople> Seated(GetWorld()); Seated)
		{
			if (const FString Words = Seated->GetWords(bItalian); !Words.IsEmpty())
			{
				Say(Words, FLinearColor(1.f, 0.95f, 0.75f));
			}
		}
		if (Weapons && Weapons->IsHere())
		{
			TArray<FString> Offers;
			Weapons->GetOffers(bItalian, Offers);
			for (const FString& Offer : Offers)
			{
				Say(Offer, FLinearColor(1.f, 0.62f, 0.35f));
			}
		}
		if (TActorIterator<ARoofTrack> Track(GetWorld()); Track)
		{
			if (const FString Words = Track->GetWords(bItalian); !Words.IsEmpty())
			{
				Say(Words, FLinearColor(1.f, 0.7f, 0.2f));
			}
		}
		if (Weapons && Weapons->IsForbidden())
		{
			Say(bItalian ? TEXT("Qui le armi restano in tasca") : TEXT("Here weapons stay in the pocket"), FLinearColor(1.f, 0.85f, 0.35f));
		}
		if (Garage && Garage->IsHere())
		{
			const TArray<FGarageCar>& Cars = Garage->GetCars();
			Say(FString::Printf(TEXT("Garage  %d/%d"), Cars.Num(), ACarGarage::Places), ACarGarage::Colour());
			if (Cast<ANeonTorinoPawn>(PlayerOwner->GetPawn()))
			{
				Say(Garage->IsFull() ? (bItalian ? TEXT("\u00C8 pieno") : TEXT("It is full")) : (bItalian ? TEXT("B: metti via l'auto (da fermo)") : TEXT("B: put the car away (when stopped)")), ACarGarage::Colour());
			}
			else
			{
				for (int32 k = 0; k < Cars.Num(); ++k)
				{
					Say(FString::Printf(TEXT("%d: %s"), k + 1, *ACarGarage::NameOf(Cars[k], bItalian)), ACarGarage::Colour());
				}
			}
		}
		if (Racket)
		{
			if (const FString Words = Racket->GetWords(bItalian); !Words.IsEmpty())
			{
				Say(Words, FLinearColor(1.f, 0.3f, 0.2f));
			}
		}
		if (Properties && Properties->GetTakings() > 0)
		{
			Say(FString::Printf(TEXT("%s  +\u20AC %d"), bItalian ? TEXT("Incasso") : TEXT("Takings"), Properties->GetTakings()), FLinearColor(1.f, 0.75f, 0.25f));
		}
		if (Deliveries->IsMechanicThere())
		{
			Say(FString::Printf(TEXT("%s %s  \u20AC %d"), bItalian ? TEXT("Meccanico in") : TEXT("Mechanic in"), *Deliveries->GetMechanicStreet(), Deliveries->GetRepairPrice()), ADeliverySystem::MechanicColour());
		}
		if (Deliveries->WasRepaired())
		{
			Say(FString::Printf(TEXT("%s  -\u20AC %d"), bItalian ? TEXT("Auto riparata") : TEXT("Car mended"), -Deliveries->GetExtra()), ADeliverySystem::MechanicColour());
		}
		else if (Deliveries->GetJump() > 0.f)
		{
			FString Which;
			if (TActorIterator<AStuntRamps> Ramps(GetWorld()); Ramps && Ramps->GetDone() > 0)
			{
				Which = FString::Printf(TEXT("  (%s %d/%d)"), bItalian ? TEXT("rampe") : TEXT("ramps"), Ramps->GetDone(), Ramps->GetNum());
			}
			Say(FString::Printf(TEXT("%s %.0f m!  +\u20AC %d%s"), bItalian ? TEXT("Salto di") : TEXT("Jump:"), Deliveries->GetJump(), Deliveries->GetExtra(), *Which), FLinearColor(1.f, 0.7f, 0.2f));
		}
		else if (Deliveries->GetExtra() > 0)
		{
			Say(FString::Printf(TEXT("%s  +\u20AC %d"), bItalian ? TEXT("Bella derapata!") : TEXT("Nice slide!"), Deliveries->GetExtra()), FLinearColor(1.f, 0.7f, 0.2f));
		}
	}
	if (const ANeonTorinoPawn* Vehicle = Cast<ANeonTorinoPawn>(Pawn); Vehicle && Vehicle->GetHandling())
	{
		if (Vehicle->GetHandling()->GetDriftTime() > 0.4f)
		{
			Write(FString::Printf(TEXT("%s  %.0f"), bItalian ? TEXT("Derapata") : TEXT("Slide"), Vehicle->GetHandling()->GetDrift()), FLinearColor(1.f, 0.7f, 0.2f), Canvas->ClipX * 0.5f - 70.f * Scale, Canvas->ClipY * 0.2f, Font, 2.f * Scale);
		}
		// speed and gear, bottom right
		if (const UChaosWheeledVehicleMovementComponent* Movement = Vehicle->GetChaosVehicleMovement())
		{
			const int32 Gear = Movement->GetCurrentGear();
			const FString Speed = FString::FromInt(FMath::RoundToInt(FMath::Abs(Movement->GetForwardSpeed()) * 0.036f));
			UFont* const Large = GEngine->GetLargeFont();
			float Wide = 0.f, High = 0.f;
			GetTextSize(Speed, Wide, High, Large, 3.2f * Scale);
			const float Edge = Canvas->ClipX - 120.f * Scale, Base = Canvas->ClipY - 40.f * Scale;
			Write(Speed, FLinearColor::White, Edge - Wide, Base - High, Large, 3.2f * Scale);
			Write(TEXT("km/h"), FLinearColor(1.f, 1.f, 1.f, 0.75f), Edge + 10.f * Scale, Base - 34.f * Scale, Font, 1.7f * Scale);
			Write(Gear < 0 ? FString(TEXT("R")) : Gear == 0 ? FString(TEXT("N")) : FString::FromInt(Gear), FLinearColor(1.f, 0.45f, 0.75f), Edge + 10.f * Scale, Base - 70.f * Scale, Font, 1.9f * Scale);
		}
		// what is left of the car, under the map
		const float Health = Vehicle->GetHandling()->GetHealth() / 100.f;
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.6f), C.X - R, C.Y + R + 6.f * Scale, 2 * R, 7.f * Scale);
		DrawRect(FMath::Lerp(FLinearColor(0.95f, 0.15f, 0.1f), FLinearColor(0.35f, 0.85f, 0.35f), Health), C.X - R, C.Y + R + 6.f * Scale, 2 * R * Health, 7.f * Scale);
	}
	if (const AOnFootPlayer* Person = Cast<AOnFootPlayer>(Pawn))
	{
		// the health of the player, under the map
		const float Health = Person->GetHealth() / 100.f;
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.6f), C.X - R, C.Y + R + 6.f * Scale, 2 * R, 7.f * Scale);
		DrawRect(FMath::Lerp(FLinearColor(0.95f, 0.15f, 0.1f), FLinearColor(0.35f, 0.85f, 0.35f), Health), C.X - R, C.Y + R + 6.f * Scale, 2 * R * Health, 7.f * Scale);
		const ANeonTorinoPlayerController* Mind = Cast<ANeonTorinoPlayerController>(PlayerOwner);
		if (Mind && Mind->Armour > 0.f)
		{
			DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.6f), C.X - R, C.Y + R + 15.f * Scale, 2 * R, 7.f * Scale);
			DrawRect(FLinearColor(0.35f, 0.65f, 1.f), C.X - R, C.Y + R + 15.f * Scale, 2 * R * Mind->Armour / 100.f, 7.f * Scale);
		}
		if (Weapons && !Person->HasFainted())
		{
			// what is in the hand, bottom right; a cross to aim with
			const FString Held = Weapons->GetName(bItalian);
			float Wide = 0.f, High = 0.f;
			GetTextSize(Held, Wide, High, Font, 1.7f * Scale);
			const float Edge = Canvas->ClipX - 40.f * Scale, Base = Canvas->ClipY - 60.f * Scale;
			Write(Held, FLinearColor(1.f, 1.f, 1.f, 0.85f), Edge - Wide, Base - High, Font, 1.7f * Scale);
			if (Weapons->IsGun())
			{
				const FString Left = FString::FromInt(Weapons->GetAmmo());
				UFont* const Large = GEngine->GetLargeFont();
				GetTextSize(Left, Wide, High, Large, 2.6f * Scale);
				Write(Left, Weapons->GetAmmo() > 0 ? FLinearColor::White : FLinearColor(1.f, 0.35f, 0.3f), Edge - Wide, Base - 40.f * Scale - High, Large, 2.6f * Scale);
				const float X = Canvas->ClipX * 0.5f, Y = Canvas->ClipY * 0.5f, Gap = (Weapons->IsAiming() ? 6.f : 14.f) * Scale, Long = 10.f * Scale, Thin = 2.f * Scale;
				const FLinearColor White(1.f, 1.f, 1.f, 0.85f);
				DrawRect(White, X - Gap - Long, Y - Thin / 2, Long, Thin);
				DrawRect(White, X + Gap, Y - Thin / 2, Long, Thin);
				DrawRect(White, X - Thin / 2, Y - Gap - Long, Thin, Long);
				DrawRect(White, X - Thin / 2, Y + Gap, Thin, Long);
			}
		}
		if (Person->HasFainted())
		{
			Write(bItalian ? TEXT("Sei svenuto") : TEXT("You fainted"), FLinearColor(1.f, 0.35f, 0.3f), Canvas->ClipX * 0.5f - 110.f * Scale, Canvas->ClipY * 0.4f, Font, 2.6f * Scale);
		}
	}
	if (const ANeonTorinoPlayerController* Mind = Cast<ANeonTorinoPlayerController>(PlayerOwner); Mind && Mind->AwakeFor > 0.f)
	{
		const FString Where = Mind->AwakeAt.IsEmpty() ? FString(bItalian ? TEXT("davanti al Santuario") : TEXT("in front of the Santuario")) : Mind->AwakeAt;
		Write(bItalian ? FString::Printf(TEXT("Ti sei ripreso: %s, cure  -\u20AC 200"), *Where) : FString::Printf(TEXT("You came round: %s, treatment  -\u20AC 200"), *Where), FLinearColor(1.f, 0.85f, 0.35f), Canvas->ClipX * 0.5f - 300.f * Scale, Canvas->ClipY * 0.2f, Font, 1.6f * Scale);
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
		if (!Helicopter)
		{
			if (TActorIterator<APoliceHelicopter> It(GetWorld()); It)
			{
				Helicopter = *It;
			}
		}
		if (const FString Words = Helicopter && Traffic->GetFine() <= 0 ? Helicopter->GetWords(bItalian) : FString(); !Words.IsEmpty())
		{
			float Wide = 0.f, High = 0.f;
			GetTextSize(Words, Wide, High, Font, 1.2f * Scale);
			Write(Words, FLinearColor(0.6f, 0.8f, 1.f), Canvas->ClipX - 28.f * Scale - Wide, 62.f * Scale, Font, 1.2f * Scale);
		}
		if (Traffic->GetFine() > 0)
		{
			const FString Text = FString::Printf(TEXT("%s -\u20AC %d"), *(FString(bItalian ? TEXT("Fermato dalla polizia") : TEXT("Stopped by the police")) + (Traffic->GetTakenTo().IsEmpty() ? FString() : TEXT(": ") + Traffic->GetTakenTo())), Traffic->GetFine());
			Write(Text, FLinearColor(1.f, 0.4f, 0.35f), 28.f * Scale, 176.f * Scale, Font, 1.6f * Scale);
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
		const FString Clock = FString::Printf(TEXT("%02d:%02d%s"), Minutes / 60, Minutes % 60, !Weather->IsRaining() ? TEXT("") : Weather->IsSnowing() ? (bItalian ? TEXT("  neve") : TEXT("  snow")) : bItalian ? TEXT("  pioggia") : TEXT("  rain"));
		Write(FString::Printf(TEXT("%s   %d\u00B0"), *CityCalendar::Name(Weather->GetDay(), bItalian), FMath::RoundToInt(Weather->GetTemperature())), FLinearColor(0.85f, 0.9f, 1.f),
			C.X - R, C.Y - R - 66.f * Scale, Font, 1.25f * Scale);
		Write(Clock, FLinearColor::White, C.X - R, C.Y - R - 40.f * Scale, Font, 1.7f * Scale);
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
		Write(Radio, FLinearColor(1.f, 0.5f, 0.85f), C.X + R + 18.f * Scale, C.Y + R - 124.f * Scale, Font, 1.5f * Scale);
	}

	const bool bOnFoot = Pawn->IsA(AOnFootPlayer::StaticClass());
	const FString Hint = bOnFoot
		? (bItalian ? TEXT("E: sali sull'auto vicina   Maiusc: corri   Mouse: colpisci, mira   Q: arma") : TEXT("E: take the nearest car   Shift: run   Mouse: strike, aim   Q: weapon"))
		: (bItalian ? TEXT("E: scendi (da fermo)   Mouse: guarda   C: telecamera   X: dietro") : TEXT("E: get out (when stopped)   Mouse: look   C: camera   X: behind"));
	Write(bItalian ? TEXT("Esc: menu   T: un'ora avanti   P: pioggia   R: radio   V: suono") : TEXT("Esc: menu   T: one hour later   P: rain   R: radio   V: sound"), FLinearColor(1.f, 1.f, 1.f, 0.7f), C.X + R + 18.f * Scale, C.Y + R - 88.f * Scale, Font, 1.0f * Scale);
	Write(Hint, FLinearColor(1.f, 1.f, 1.f, 0.7f), C.X + R + 18.f * Scale, C.Y + R - 64.f * Scale, Font, 1.0f * Scale);
}
