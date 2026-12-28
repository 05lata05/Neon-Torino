// Plays the game's sounds (City/CitySound.h) into numbers, without Unreal: levels, no clicks to infinity, no silence.
//   cl /std:c++17 /O2 /EHsc tests/city_sound.cpp && city_sound.exe [folder for the .wav files]
#include "../unreal/NeonTorino/Source/NeonTorino/City/CitySound.h"

#include <cstdio>
#include <functional>
#include <string>
#include <vector>

static int Bad = 0;

static void Try(const char* Name, float Low, float High, const std::string& Folder, std::function<void(FCitySoundState&, float)> Set, float Seconds = 4.f)
{
	static FCitySound* Sound;
	Sound = new FCitySound;
	const int Rate = 48000, Block = 480;
	Sound->Start(float(Rate));
	std::vector<float> Out(size_t(Seconds * Rate) * 2);
	for (size_t i = 0; i + Block * 2 <= Out.size(); i += Block * 2)
	{
		Set(Sound->In, float(i / 2) / Rate);
		Sound->Fill(&Out[i], Block);
	}
	double Sum = 0;
	float Peak = 0;
	bool bFinite = true;
	for (float X : Out)
	{
		bFinite &= std::isfinite(X);
		Sum += double(X) * X;
		Peak = std::fmax(Peak, std::fabs(X));
	}
	const float Rms = float(std::sqrt(Sum / Out.size()));
	const bool bOk = bFinite && Peak < 0.9f && Rms >= Low && Rms <= High;
	Bad += !bOk;
	std::printf("%-14s rms %.4f peak %.3f %s\n", Name, Rms, Peak, bOk ? "ok" : "WRONG");
	if (!Folder.empty())
	{
		FILE* F = nullptr;
#ifdef _MSC_VER
		fopen_s(&F, (Folder + "/" + Name + ".wav").c_str(), "wb");
#else
		F = std::fopen((Folder + "/" + Name + ".wav").c_str(), "wb");
#endif
		if (F)
		{
			const uint32_t Data = uint32_t(Out.size() * 2), Riff = Data + 36, Fmt = 16, Hz = Rate, Bytes = Rate * 4;
			const uint16_t Pcm = 1, Two = 2, Align = 4, Bits = 16;
			std::fwrite("RIFF", 1, 4, F); std::fwrite(&Riff, 4, 1, F); std::fwrite("WAVEfmt ", 1, 8, F); std::fwrite(&Fmt, 4, 1, F);
			std::fwrite(&Pcm, 2, 1, F); std::fwrite(&Two, 2, 1, F); std::fwrite(&Hz, 4, 1, F); std::fwrite(&Bytes, 4, 1, F);
			std::fwrite(&Align, 2, 1, F); std::fwrite(&Bits, 2, 1, F); std::fwrite("data", 1, 4, F); std::fwrite(&Data, 4, 1, F);
			for (float X : Out)
			{
				const int16_t S = int16_t(X * 32000.f);
				std::fwrite(&S, 2, 1, F);
			}
			std::fclose(F);
		}
	}
	delete Sound;
}

int main(int Argc, char** Argv)
{
	const std::string Dir = Argc > 1 ? Argv[1] : "";
	using S = FCitySoundState;
	Try("silence", 0.f, 0.0001f, Dir, [](S&, float) {});
	Try("idle", 0.01f, 0.12f, Dir, [](S& I, float) { I.Engine = 1.f; });
	Try("accelerate", 0.05f, 0.35f, Dir, [](S& I, float T) { I.Engine = 1.f; I.Throttle = 1.f; I.Rpm = 1500.f + 1300.f * T; I.Speed = 6.f * T; });
	Try("skid", 0.03f, 0.35f, Dir, [](S& I, float T) { I.Speed = 15.f; I.Skid = T > 1.f && T < 3.f ? 1.f : 0.f; });
	Try("rain", 0.01f, 0.12f, Dir, [](S& I, float) { I.Rain = 1.f; I.Wet = 1.f; });
	Try("rain_roof", 0.001f, 0.05f, Dir, [](S& I, float) { I.Rain = 1.f; I.Open = 0.f; });
	Try("city_day", 0.002f, 0.08f, Dir, [](S& I, float) { I.Hum = 1.f; I.Birds = 1.f; }, 12.f);
	Try("tram", 0.005f, 0.15f, Dir, [](S& I, float) { I.Tram = 1.f; });
	Try("helicopter", 0.01f, 0.4f, Dir, [](S& I, float) { I.Rotor = 1.f; });
	Try("siren", 0.02f, 0.2f, Dir, [](S& I, float) { I.Siren = 1.f; });
	Try("bells", 0.004f, 0.12f, Dir, [](S& I, float) { I.Bells = 3; }, 9.f);
	Try("steps", 0.0005f, 0.1f, Dir, [](S& I, float T) { I.Steps = int32_t(T * 2.f); });
	Try("bump", 0.005f, 0.3f, Dir, [](S& I, float T) { static int Last = -1; if (int(T) != Last) { Last = int(T); I.Bump = 0.8f; } });
	Try("radio_mole", 0.02f, 0.25f, Dir, [](S& I, float) { I.Radio = 1; }, 40.f);
	Try("radio_lounge", 0.01f, 0.25f, Dir, [](S& I, float) { I.Radio = 2; }, 24.f);
	Try("shot", 0.005f, 0.4f, Dir, [](S& I, float T) { static int Last = -1; if (int(T) != Last) { Last = int(T); I.Shot = 1.f; } });
	Try("everything", 0.05f, 0.5f, Dir, [](S& I, float T) { I.Engine = I.Throttle = I.Skid = I.Rain = I.Wet = I.Hum = I.Siren = I.Tram = 1.f; I.Rpm = 5500.f; I.Speed = 40.f; I.Radio = 1; if (int(T * 10) % 10 == 0) I.Bump = 1.f; });
	return Bad;
}
