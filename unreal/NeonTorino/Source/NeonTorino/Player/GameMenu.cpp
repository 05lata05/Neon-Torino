#include "GameMenu.h"

#include "CarGarage.h"
#include "Weaponry.h"
#include "DeliverySystem.h"
#include "City/CityAudio.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/GameUserSettings.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "Internationalization/Culture.h"
#include "Internationalization/Internationalization.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/Parse.h"

namespace
{
	const TCHAR* const Section = TEXT("NeonTorino");
	int32 Tongue = -1; // 1 Italian, 0 English, -1 not known yet

	ACityAudio* AudioOf(const UWorld* World)
	{
		TActorIterator<ACityAudio> It(World);
		return It ? *It : nullptr;
	}
}

bool FGameMenu::IsItalian()
{
	if (Tongue < 0)
	{
		FString Kept;
		GConfig->GetString(Section, TEXT("Language"), Kept, GGameUserSettingsIni);
		const FString Code = Kept.IsEmpty() ? FInternationalization::Get().GetCurrentLanguage()->GetTwoLetterISOLanguageName() : Kept;
		Tongue = Code == TEXT("it") ? 1 : 0;
	}
	return Tongue == 1;
}

void FGameMenu::Begin(APlayerController* Player)
{
	if (!FApp::IsUnattended() || FParse::Param(FCommandLine::Get(), TEXT("menu"))) // -menu: to try it in an automatic run
	{
		Wait = 0.8f; // the first pictures are still without the camera behind the car
	}
}

void FGameMenu::Open(APlayerController* Player, bool bYes)
{
	bOpen = bYes;
	bPlayed |= !bYes;
	Row = 0;
	Player->SetPause(bYes);
}

bool FGameMenu::Keys(APlayerController* Player)
{
	if (Wait > 0.f)
	{
		Wait -= Player->GetWorld()->GetDeltaSeconds();
		if (Wait <= 0.f)
		{
			Open(Player, true);
			return true;
		}
		return false;
	}
	auto Hit = [Player](std::initializer_list<FKey> Keys)
	{
		for (const FKey& Key : Keys)
		{
			if (Player->WasInputKeyJustPressed(Key))
			{
				return true;
			}
		}
		return false;
	};
	if (Hit({EKeys::Escape, EKeys::F1, EKeys::Gamepad_Special_Right}))
	{
		Open(Player, !bOpen);
		return true;
	}
	if (!bOpen)
	{
		return false;
	}
	if (Hit({EKeys::Up, EKeys::W, EKeys::Gamepad_DPad_Up}))
	{
		Row = (Row + NumRows - 1) % NumRows;
	}
	if (Hit({EKeys::Down, EKeys::S, EKeys::Gamepad_DPad_Down}))
	{
		Row = (Row + 1) % NumRows;
	}
	if (Hit({EKeys::Enter, EKeys::SpaceBar, EKeys::Gamepad_FaceButton_Bottom}))
	{
		Choose(Player, 0);
	}
	else if (Row != Play && Row != Quit)
	{
		const int32 Step = int32(Hit({EKeys::Right, EKeys::D, EKeys::Gamepad_DPad_Right})) - int32(Hit({EKeys::Left, EKeys::A, EKeys::Gamepad_DPad_Left}));
		if (Step != 0)
		{
			Choose(Player, Step);
		}
	}
	return true;
}

void FGameMenu::Choose(APlayerController* Player, int32 Step)
{
	UGameUserSettings* Settings = GEngine->GetGameUserSettings();
	ACityAudio* Audio = AudioOf(Player->GetWorld());
	switch (Row)
	{
	case Play:
		Open(Player, false);
		break;
	case Sound:
		if (Audio)
		{
			Audio->ToggleSound();
		}
		break;
	case Radio:
		if (Audio)
		{
			Audio->NextRadio();
		}
		break;
	case Quality:
		if (Settings)
		{
			// low, medium, high, epic; the levels start again at the end
			const int32 Now = FMath::Clamp(Settings->GetOverallScalabilityLevel(), 0, 3);
			Settings->SetOverallScalabilityLevel((Now + (Step < 0 ? 3 : 1)) % 4);
			Settings->ApplyNonResolutionSettings();
			Settings->SaveSettings();
		}
		break;
	case Screen:
		if (Settings)
		{
			const bool bFull = Settings->GetFullscreenMode() != EWindowMode::Windowed;
			Settings->SetFullscreenMode(bFull ? EWindowMode::Windowed : EWindowMode::WindowedFullscreen);
			Settings->SetScreenResolution(bFull ? FIntPoint(1280, 720) : Settings->GetDesktopResolution());
			Settings->ApplyResolutionSettings(false);
			Settings->SaveSettings();
		}
		break;
	case Language:
		Tongue = IsItalian() ? 0 : 1;
		GConfig->SetString(Section, TEXT("Language"), Tongue ? TEXT("it") : TEXT("en"), GGameUserSettingsIni);
		GConfig->Flush(false, GGameUserSettingsIni);
		break;
	default:
		UKismetSystemLibrary::QuitGame(Player, Player, EQuitPreference::Quit, false);
	}
}

FString FGameMenu::Label(const UWorld* World, int32 Which) const
{
	const bool bIt = IsItalian();
	UGameUserSettings* Settings = GEngine->GetGameUserSettings();
	const ACityAudio* Audio = AudioOf(World);
	switch (Which)
	{
	case Play:
		return bPlayed ? (bIt ? TEXT("Continua") : TEXT("Continue")) : (bIt ? TEXT("Gioca") : TEXT("Play"));
	case Sound:
		return FString(bIt ? TEXT("Suono: ") : TEXT("Sound: ")) + (Audio && Audio->IsSoundOn() ? (bIt ? TEXT("acceso") : TEXT("on")) : (bIt ? TEXT("spento") : TEXT("off")));
	case Radio:
	{
		const FString Name = Audio ? Audio->GetRadioName() : FString();
		return TEXT("Radio: ") + (Name.IsEmpty() ? FString(bIt ? TEXT("spenta") : TEXT("off")) : Name);
	}
	case Quality:
	{
		const TCHAR* const It[] = {TEXT("bassa"), TEXT("media"), TEXT("alta"), TEXT("massima")};
		const TCHAR* const En[] = {TEXT("low"), TEXT("medium"), TEXT("high"), TEXT("best")};
		const int32 Level = Settings ? Settings->GetOverallScalabilityLevel() : -1;
		const FString Name = Level < 0 ? FString(bIt ? TEXT("su misura") : TEXT("custom")) : FString((bIt ? It : En)[FMath::Min(Level, 3)]);
		return FString(bIt ? TEXT("Grafica: ") : TEXT("Graphics: ")) + Name;
	}
	case Screen:
	{
		const bool bFull = Settings && Settings->GetFullscreenMode() != EWindowMode::Windowed;
		return FString(bIt ? TEXT("Schermo intero: ") : TEXT("Full screen: ")) + (bFull ? (bIt ? TEXT("s\u00EC") : TEXT("yes")) : TEXT("no"));
	}
	case Language:
		return bIt ? TEXT("Lingua: italiano") : TEXT("Language: English");
	default:
		return bIt ? TEXT("Esci dal gioco") : TEXT("Quit");
	}
}

void FGameMenu::Draw(AHUD* Hud, float Width, float Height) const
{
	const bool bIt = IsItalian();
	const float K = Height / 1080.f, Left = Width * 0.09f, Right = Width * 0.53f;
	UFont* Font = GEngine->GetLargeFont();
	const FLinearColor Pink(1.f, 0.25f, 0.65f), Blue(0.2f, 0.85f, 1.f), Pale(0.85f, 0.87f, 0.92f);
	Hud->DrawRect(FLinearColor(0.008f, 0.01f, 0.03f, 0.84f), 0, 0, Width, Height);
	Hud->DrawRect(Pink, Left, 238.f * K, Width * 0.3f, 4.f * K);
	Hud->DrawText(TEXT("NEON TORINO"), Pink, Left, 130.f * K, Font, 4.2f * K);
	Hud->DrawText(bIt ? TEXT("Santa Rita, Torino") : TEXT("Santa Rita, Turin"), Blue, Left, 254.f * K, Font, 1.5f * K);
	for (int32 i = 0; i < NumRows; ++i)
	{
		const float Y = (360.f + 66.f * i) * K;
		if (i == Row)
		{
			Hud->DrawRect(FLinearColor(1.f, 0.25f, 0.65f, 0.25f), Left - 20.f * K, Y - 10.f * K, Width * 0.36f, 54.f * K);
			Hud->DrawRect(Pink, Left - 20.f * K, Y - 10.f * K, 6.f * K, 54.f * K);
		}
		Hud->DrawText(Label(Hud->GetWorld(), i), i == Row ? FLinearColor::White : Pale, Left, Y, Font, 1.9f * K);
	}
	Hud->DrawText(bIt ? TEXT("Frecce e Invio per scegliere, Esc per tornare al gioco") : TEXT("Arrows and Enter to choose, Esc to go back to the game"), Pale, Left, 860.f * K, Font, 1.2f * K);

	const TCHAR* const Lines[][2] = {
		{TEXT("W A S D|guida, cammina"), TEXT("W A S D|drive, walk")},
		{TEXT("Spazio|freno a mano, salta"), TEXT("Space|handbrake, jump")},
		{TEXT("E|scendi, sali su un'auto o su un bus alla fermata"), TEXT("E|get out, take a car or a bus at its stop")},
		{TEXT("F|fai qualcosa, sui cerchi verde acqua dentro i posti"), TEXT("F|do something, on the sea-green rings inside the places")},
		{TEXT("G|parla con chi hai davanti"), TEXT("G|talk to who is in front of you")},
		{TEXT("Mouse sx  dx  Q|colpisci, mira, cambia arma (a piedi)"), TEXT("Mouse L  R  Q|strike, aim, next weapon (on foot)")},
		{TEXT("Maiusc|corri"), TEXT("Shift|run")},
		{TEXT("Mouse  C  X|guardati intorno, telecamera, dietro"), TEXT("Mouse  C  X|look around, camera, behind")},
		{TEXT("R   V|radio, suono"), TEXT("R   V|radio, sound")},
		{TEXT("T   N   P|un'ora, un giorno avanti; pioggia"), TEXT("T   N   P|one hour, one day later; rain")},
	};
	Hud->DrawText(bIt ? TEXT("Comandi") : TEXT("Keys"), Blue, Right, 360.f * K, Font, 1.9f * K);
	for (int32 i = 0; i < UE_ARRAY_COUNT(Lines); ++i)
	{
		FString Key, What;
		FString(Lines[i][bIt ? 0 : 1]).Split(TEXT("|"), &Key, &What);
		Hud->DrawText(Key, FLinearColor::White, Right, (412.f + 30.f * i) * K, Font, 1.35f * K);
		Hud->DrawText(What, Pale, Right + 210.f * K, (412.f + 30.f * i) * K, Font, 1.35f * K);
	}
	const TPair<FLinearColor, const TCHAR*> Jobs[] = {
		{FLinearColor(1.f, 0.75f, 0.05f), bIt ? TEXT("giallo: un pacco da consegnare") : TEXT("yellow: a parcel to deliver")},
		{FLinearColor::White, bIt ? TEXT("bianco: un passeggero, fermati accanto") : TEXT("white: a passenger, stop next to them")},
		{FLinearColor(1.f, 0.12f, 0.1f), bIt ? TEXT("rosso: una corsa contro tre auto, otto tappe") : TEXT("red: a race against three cars, eight gates")},
		{ADeliverySystem::ColourOf(EJob::Heist), bIt ? TEXT("viola: un colpo, tre casse e la polizia dietro") : TEXT("violet: a heist, three crates and the police behind")},
		{FLinearColor(0.1f, 0.9f, 0.3f), bIt ? TEXT("verde: il meccanico, se l'auto \u00E8 rovinata") : TEXT("green: the mechanic, when the car is damaged")},
		{FLinearColor(0.15f, 0.45f, 1.f), bIt ? TEXT("cerchio blu: attivit\u00E0 in vendita, B per comprare") : TEXT("blue ring: a business for sale, B to buy it")},
		{ACarGarage::Colour(), bIt ? TEXT("cerchio verde: il garage, B e i tasti 1-6") : TEXT("green ring: the garage, B and keys 1-6")},
		{AWeaponry::Colour(), bIt ? TEXT("cerchio arancione: l'armeria, a piedi, tasti 1-5") : TEXT("orange ring: the gun shop, on foot, keys 1-5")},
	};
	Hud->DrawText(bIt ? TEXT("Lavori: entra in un raggio di luce") : TEXT("Jobs: drive into a beam of light"), Blue, Right, 722.f * K, Font, 1.9f * K);
	for (int32 i = 0; i < UE_ARRAY_COUNT(Jobs); ++i)
	{
		const float Y = (772.f + 35.f * i) * K;
		Hud->DrawRect(Jobs[i].Key, Right, Y + 6.f * K, 18.f * K, 18.f * K);
		Hud->DrawText(Jobs[i].Value, Pale, Right + 34.f * K, Y, Font, 1.4f * K);
	}
}
