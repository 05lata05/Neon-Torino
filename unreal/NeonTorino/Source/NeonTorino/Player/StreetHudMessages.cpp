#include "StreetHud.h"

#include "City/Texts.h"
#include "City/CityPeople.h"
#include "City/CityGroups.h"
#include "City/RoomPeople.h"
#include "DeliverySystem.h"
#include "CarGarage.h"
#include "City/ShopInteriors.h"
#include "CityActivities.h"
#include "PropertySystem.h"
#include "Racket.h"
#include "RoofTrack.h"
#include "StuntRamps.h"
#include "Engine/Canvas.h"
#include "Engine/Font.h"
#include "City/CitySystems.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "NeonTorinoPawn.h"
#include "Transit/CityTraffic.h"
#include "Transit/TramNetwork.h"
#include "Weaponry.h"

void AStreetHud::WriteLine(FFrame& Frame, const FString& Text, const FLinearColor& Colour)
{
	const float Scale = Frame.Scale, Left = 28.f * Scale;
	float& Row = Frame.Row;
	float Wide = 0.f, Tall = 0.f;
	GetTextSize(Text, Wide, Tall, Frame.Font, 1.4f * Scale);
	DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.45f), Left - 8.f * Scale, (Row - 3.f) * Scale, Wide + 16.f * Scale, 30.f * Scale);
	Write(Text, Colour, Left, Row * Scale, Frame.Font, 1.4f * Scale);
	Row += 32.f;
}

void AStreetHud::DrawJob(FFrame& Frame)
{
	const float Scale = Frame.Scale;
	UFont* const Font = Frame.Font;
	if (!Deliveries)
	{
		return;
	}
	const float Left = 28.f * Scale;
	Write(FString::Printf(TEXT("\u20AC %d"), Deliveries->GetMoney()), FLinearColor(0.55f, 0.95f, 0.5f), Left, 24.f * Scale, Font, 2.f * Scale);
	auto Say = [&](const FString& Text, const FLinearColor& Colour) { WriteLine(Frame, Text, Colour); };
	const int32 Result = Deliveries->GetLastResult();
	const EJob Kind = Deliveries->GetJob();
	const TCHAR* const Medals[] = {Texts::Fourth(bItalian), Texts::Third(bItalian), Texts::Second(bItalian), Texts::First(bItalian)};
	const TCHAR* const Medal = Medals[FMath::Clamp(Deliveries->GetMedal(), 0, 3)];
	if (Deliveries->IsUnderWay())
	{
		const int32 T = FMath::Max(0, int32(Deliveries->GetTimeLeft())), Since = int32(Deliveries->GetTime());
		const FLinearColor Colour = ADeliverySystem::ColourOf(Kind);
		if (Kind == EJob::Race)
		{
			Say(FString::Printf(TEXT("%s %d/%d   %d:%02d   %s \u20AC %d"), Texts::RaceGate(bItalian), Deliveries->GetGate() + 1, Deliveries->GetNumGates(), Since / 60, Since % 60, Medal, Deliveries->GetReward()), Colour);
		}
		else if (Kind == EJob::Heist)
		{
			const bool bHome = Deliveries->GetGate() == 3;
			const FString What = Deliveries->IsFollowed() ? FString(Texts::LosePoliceComeBack(bItalian))
				: bHome										 ? FString::Printf(TEXT("%s %s"), Texts::LosePoliceGetTo(bItalian), *Deliveries->GetStreet())
															 : FString::Printf(TEXT("%s %d/3 %s %s"), Texts::Crate(bItalian), Deliveries->GetGate() + 1, TEXT("in"), *Deliveries->GetStreet());
			Say(FString::Printf(TEXT("%s   %d:%02d   \u20AC %d"), *What, T / 60, T % 60, Deliveries->GetReward()), Colour);
		}
		else
		{
			const TCHAR* const What = Kind == EJob::Taxi ? Texts::TakeThePassengerTo(bItalian) : Texts::DeliverTo(bItalian);
			Say(FString::Printf(TEXT("%s %s   %d:%02d   \u20AC %d"), What, *Deliveries->GetStreet(), T / 60, T % 60, Deliveries->GetReward()), Colour);
		}
	}
	else if (Result != 0)
	{
		const FString Done = Kind == EJob::Heist ? FString(Texts::TheHeistIsDone(bItalian))
			: Kind == EJob::Race ? FString::Printf(TEXT("%s: %s"), Texts::RaceOver(bItalian), Medal)
			: Kind == EJob::Taxi				 ? FString(Texts::PassengerThere(bItalian))
												 : FString(Texts::Delivered(bItalian));
		Say(Result > 0 ? FString::Printf(TEXT("%s  +\u20AC %d"), *Done, Deliveries->GetReward()) : Kind == EJob::Race && Deliveries->GetTimeLeft() > 0.f ? FString(Texts::FourthNoPrize(bItalian))
			: Kind == EJob::Heist && Deliveries->GetTimeLeft() > 0.f ? FString(Texts::HeistOverTheyCaughtYou(bItalian))
			: FString(Texts::TooLate(bItalian)), FLinearColor(1.f, 0.85f, 0.35f));
	}
	else
	{
		const TPair<EJob, const TCHAR*> Offers[] = {{EJob::Parcel, Texts::ParcelToPickUpIn(bItalian)},
			{EJob::Taxi, Texts::PassengerWaitingIn(bItalian)}, {EJob::Race, Texts::RaceFrom(bItalian)},
			{EJob::Heist, Texts::HeistIn(bItalian)}};
		for (const TPair<EJob, const TCHAR*>& Offer : Offers)
		{
			if (Deliveries->GetOffer(Offer.Key).bThere)
			{
				Say(FString::Printf(TEXT("%s %s"), Offer.Value, *Deliveries->GetOffer(Offer.Key).Street), ADeliverySystem::ColourOf(Offer.Key));
			}
		}
	}
}

void AStreetHud::DrawPlaces(FFrame& Frame)
{
	const float Scale = Frame.Scale;
	if (!Deliveries)
	{
		return;
	}
	auto Say = [&](const FString& Text, const FLinearColor& Colour) { WriteLine(Frame, Text, Colour); };
	if (Properties && Properties->GetAll().IsValidIndex(Properties->GetHere()))
	{
		const FBusiness& One = Properties->GetAll()[Properties->GetHere()];
		const TCHAR* const Name = bItalian ? *One.Italian : *One.English;
		const FLinearColor Blue(0.45f, 0.7f, 1.f), Gold(1.f, 0.75f, 0.25f);
		if (One.bMine)
		{
			Say(FString::Printf(TEXT("%s: %s"), Name, Texts::YourBusiness(bItalian)), Gold);
		}
		else
		{
			Say(FString::Printf(TEXT("%s   \u20AC %d   (+\u20AC %d %s)"), Name, One.Price, Properties->PerMinute(One), Texts::AMinute(bItalian)), Blue);
			Say(Properties->IsTooDear() ? Texts::NotEnoughMoney(bItalian) : Texts::BuyKey(bItalian), Blue);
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
	if (AShopInteriors* const Shops = FindSystem<AShopInteriors>(GetWorld()))
	{
		if (const FString Words = Shops->GetWords(bItalian); !Words.IsEmpty())
		{
			Say(Words, FLinearColor(0.35f, 1.f, 0.8f));
		}
	}
	if (ACityPeople* const Someone = FindSystem<ACityPeople>(GetWorld()))
	{
		if (const FString Words = Someone->GetWords(bItalian); !Words.IsEmpty())
		{
			Say(Words, FLinearColor(1.f, 0.95f, 0.75f));
		}
	}
	if (ACityTraffic* const Buses = FindSystem<ACityTraffic>(GetWorld()))
	{
		if (const FString Words = Buses->GetWords(bItalian); !Words.IsEmpty())
		{
			Say(Words, FLinearColor(1.f, 0.8f, 0.25f));
		}
	}
	if (ATramNetwork* const Trams = FindSystem<ATramNetwork>(GetWorld()))
	{
		if (const FString Words = Trams->GetWords(bItalian); !Words.IsEmpty())
		{
			Say(Words, FLinearColor(1.f, 0.8f, 0.25f));
		}
	}
	if (ACityGroups* const Group = FindSystem<ACityGroups>(GetWorld()))
	{
		if (const FString Words = Group->GetWords(bItalian); !Words.IsEmpty())
		{
			Say(Words, FLinearColor(1.f, 0.95f, 0.75f));
		}
	}
	if (ARoomPeople* const Seated = FindSystem<ARoomPeople>(GetWorld()))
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
	if (ARoofTrack* const Track = FindSystem<ARoofTrack>(GetWorld()))
	{
		if (const FString Words = Track->GetWords(bItalian); !Words.IsEmpty())
		{
			Say(Words, FLinearColor(1.f, 0.7f, 0.2f));
		}
	}
	if (Weapons && Weapons->IsForbidden())
	{
		Say(Texts::NoWeaponsHere(bItalian), FLinearColor(1.f, 0.85f, 0.35f));
	}
	if (Garage && Garage->IsHere())
	{
		const TArray<FGarageCar>& Cars = Garage->GetCars();
		Say(FString::Printf(TEXT("Garage  %d/%d"), Cars.Num(), ACarGarage::Places), ACarGarage::Colour());
		if (Cast<ANeonTorinoPawn>(PlayerOwner->GetPawn()))
		{
			Say(Garage->IsFull() ? Texts::ItIsFull(bItalian) : Texts::PutAwayKey(bItalian), ACarGarage::Colour());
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
}

void AStreetHud::DrawGains(FFrame& Frame)
{
	if (!Deliveries)
	{
		return;
	}
	auto Say = [&](const FString& Text, const FLinearColor& Colour) { WriteLine(Frame, Text, Colour); };
	if (Properties && Properties->GetTakings() > 0)
	{
		Say(FString::Printf(TEXT("%s  +\u20AC %d"), Texts::Takings(bItalian), Properties->GetTakings()), FLinearColor(1.f, 0.75f, 0.25f));
	}
	if (Deliveries->IsMechanicThere())
	{
		Say(FString::Printf(TEXT("%s %s  \u20AC %d"), Texts::MechanicIn(bItalian), *Deliveries->GetMechanicStreet(), Deliveries->GetRepairPrice()), ADeliverySystem::MechanicColour());
	}
	if (Deliveries->WasRepaired())
	{
		Say(FString::Printf(TEXT("%s  -\u20AC %d"), Texts::CarMended(bItalian), -Deliveries->GetExtra()), ADeliverySystem::MechanicColour());
	}
	else if (Deliveries->GetJump() > 0.f)
	{
		FString Which;
		if (AStuntRamps* const Ramps = FindSystem<AStuntRamps>(GetWorld()); Ramps && Ramps->GetDone() > 0)
		{
			Which = FString::Printf(TEXT("  (%s %d/%d)"), Texts::Ramps(bItalian), Ramps->GetDone(), Ramps->GetNum());
		}
		Say(FString::Printf(TEXT("%s %.0f m!  +\u20AC %d%s"), Texts::Jump(bItalian), Deliveries->GetJump(), Deliveries->GetExtra(), *Which), FLinearColor(1.f, 0.7f, 0.2f));
	}
	else if (Deliveries->GetExtra() > 0)
	{
		Say(FString::Printf(TEXT("%s  +\u20AC %d"), Texts::NiceSlide(bItalian), Deliveries->GetExtra()), FLinearColor(1.f, 0.7f, 0.2f));
	}
}
