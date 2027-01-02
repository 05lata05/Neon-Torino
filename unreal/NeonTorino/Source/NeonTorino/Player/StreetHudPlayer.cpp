#include "StreetHud.h"

#include "City/Texts.h"
#include "CarHandling.h"
#include "Transit/PoliceHelicopter.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "NeonTorinoPlayerController.h"
#include "NeonTorinoPawn.h"
#include "OnFootPlayer.h"
#include "Transit/CityTraffic.h"
#include "Weaponry.h"

void AStreetHud::DrawPlayer(FFrame& Frame)
{
	const APawn* const Pawn = Frame.Pawn;
	const float Scale = Frame.Scale;
	const float R = Frame.R; // pixels
	const FVector2D C = Frame.C;
	UFont* const Font = Frame.Font;
	if (const ANeonTorinoPawn* Vehicle = Cast<ANeonTorinoPawn>(Pawn); Vehicle && Vehicle->GetHandling())
	{
		if (Vehicle->GetHandling()->GetDriftTime() > 0.4f)
		{
			Write(FString::Printf(TEXT("%s  %.0f"), Texts::Slide(bItalian), Vehicle->GetHandling()->GetDrift()), FLinearColor(1.f, 0.7f, 0.2f), Canvas->ClipX * 0.5f - 70.f * Scale, Canvas->ClipY * 0.2f, Font, 2.f * Scale);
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
			Write(Texts::YouFainted(bItalian), FLinearColor(1.f, 0.35f, 0.3f), Canvas->ClipX * 0.5f - 110.f * Scale, Canvas->ClipY * 0.4f, Font, 2.6f * Scale);
		}
	}
	if (const ANeonTorinoPlayerController* Mind = Cast<ANeonTorinoPlayerController>(PlayerOwner); Mind && Mind->AwakeFor > 0.f)
	{
		const FString Where = Mind->AwakeAt.IsEmpty() ? FString(Texts::InFrontOfTheSantuario(bItalian)) : Mind->AwakeAt;
		Write(bItalian ? FString::Printf(TEXT("Ti sei ripreso: %s, cure  -\u20AC 200"), *Where) : FString::Printf(TEXT("You came round: %s, treatment  -\u20AC 200"), *Where), FLinearColor(1.f, 0.85f, 0.35f), Canvas->ClipX * 0.5f - 300.f * Scale, Canvas->ClipY * 0.2f, Font, 1.6f * Scale);
	}
}

void AStreetHud::DrawPolice(FFrame& Frame)
{
	const float Scale = Frame.Scale;
	UFont* const Font = Frame.Font;
	if (Traffic)
	{
		// wanted level: red squares at the top right, five at most
		const float K2 = 22.f * Scale;
		for (int32 i = 0; i < Traffic->GetWanted(); ++i)
		{
			DrawRect(FLinearColor(0.95f, 0.15f, 0.1f), Canvas->ClipX - 28.f * Scale - (i + 1) * (K2 + 8.f * Scale), 28.f * Scale, K2, K2);
		}
		if (const FString Words = Helicopter && Traffic->GetFine() <= 0 ? Helicopter->GetWords(bItalian) : FString(); !Words.IsEmpty())
		{
			float Wide = 0.f, High = 0.f;
			GetTextSize(Words, Wide, High, Font, 1.2f * Scale);
			Write(Words, FLinearColor(0.6f, 0.8f, 1.f), Canvas->ClipX - 28.f * Scale - Wide, 62.f * Scale, Font, 1.2f * Scale);
		}
		if (Traffic->GetFine() > 0)
		{
			const FString Text = FString::Printf(TEXT("%s -\u20AC %d"), *(FString(Texts::StoppedByThePolice(bItalian)) + (Traffic->GetTakenTo().IsEmpty() ? FString() : TEXT(": ") + Traffic->GetTakenTo())), Traffic->GetFine());
			Write(Text, FLinearColor(1.f, 0.4f, 0.35f), 28.f * Scale, 176.f * Scale, Font, 1.6f * Scale);
		}
	}
}
