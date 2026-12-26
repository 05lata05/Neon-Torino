// The menu: title, what the keys do, sound, radio, picture quality, full screen, language, quit. It opens when the game
// starts (not in automatic runs) and with Esc or F1 (Start on a gamepad); the game stands still behind it. Drawn with the
// canvas by Player/StreetHud, keys read by the player controller. Choices are kept in GameUserSettings.ini.
#pragma once

#include "CoreMinimal.h"

class AHUD;
class APlayerController;

class FGameMenu
{
public:
	// the language chosen here, or that of the system
	static bool IsItalian();

	bool IsOpen() const { return bOpen; }
	// reads the choices kept from the last time and opens the menu, unless nobody is watching
	void Begin(APlayerController* Player);
	// call it every tick, also when the game is paused; true: the menu is open, other keys are not for the game
	bool Keys(APlayerController* Player);
	void Draw(AHUD* Hud, float Width, float Height) const;

private:
	enum ERow
	{
		Play,
		Sound,
		Radio,
		Quality,
		Screen,
		Language,
		Quit,
		NumRows
	};
	bool bOpen = false, bPlayed = false;
	float Wait = 0.f; // seconds before the menu opens by itself
	int32 Row = 0;

	void Open(APlayerController* Player, bool bYes);
	void Choose(APlayerController* Player, int32 Step);
	FString Label(const UWorld* World, int32 Which) const;
};
