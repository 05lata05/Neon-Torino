// The sounds of the game, computed sample by sample: engine, tyres, road, rain, hum of the city, birds, trams, siren, bells,
// steps, bumps and the two car radios. Plain C++ without Unreal, so that it can be tried on its own (tests/city_sound.cpp).
// City/CityAudio gives it the state of the game and plays it.
//
// Reused: the music of Radio Mole FM and Po Lounge (chords, rhythm, speed) and the two notes of the siren are those of our
// browser game (src/audio/radio.js, sfx.js).
// Invented details: every sound; nothing is recorded, no real station, no real music. The bells strike the hours.
#pragma once

#include <atomic>
#include <cmath>
#include <cstdint>

struct FCitySoundState
{
	// 0..1 unless said otherwise; written by the game, read by the sound
	std::atomic<float> Engine{0.f}, Rpm{900.f} /* turns a minute */, Throttle{0.f}, Speed{0.f} /* m/s */, Skid{0.f};
	std::atomic<float> Wet{0.f}, Rain{0.f}, Open{1.f}, Hum{0.f}, Birds{0.f}, Tram{0.f}, Siren{0.f}, SirenPan{0.f}, Rotor{0.f} /* the police helicopter */;
	std::atomic<int32_t> Radio{0}; // 0 off, 1 Radio Mole FM, 2 Po Lounge
	// events: raise the counter, the sound plays once for each
	std::atomic<int32_t> Steps{0}, Bells{0};
	std::atomic<float> Shot{0.f}; // the same for a gun: how loud
	std::atomic<float> Bump{0.f}; // strength of the last bump, taken by the sound
};

class FCitySound
{
public:
	FCitySoundState In;

	void Start(float SampleRate)
	{
		Rate = SampleRate;
		StepTime = 0.0;
	}

	// Out: Frames pairs left, right
	void Fill(float* Out, int32_t Frames)
	{
		const float Radio0 = float(In.Radio.load());
		for (int32_t f = 0; f < Frames; ++f)
		{
			Ease(sEngine, In.Engine, 6.f);
			Ease(sRpm, In.Rpm, 9.f);
			Ease(sThrottle, In.Throttle, 10.f);
			Ease(sSpeed, In.Speed, 5.f);
			Ease(sSkid, In.Skid, 14.f);
			Ease(sWet, In.Wet, 1.f);
			Ease(sRain, In.Rain, 1.f);
			Ease(sOpen, In.Open, 4.f);
			Ease(sHum, In.Hum, 0.5f);
			Ease(sTram, In.Tram, 2.f);
			Ease(sSiren, In.Siren, 3.f);
			Ease(sPan, In.SirenPan, 3.f);
			Ease(sRotor, In.Rotor, 2.f);
			Ease(sRadio, Radio0 > 0.f ? 1.f : 0.f, 3.f);
			float L = 0.f, R = 0.f;
			const float N1 = Noise(), N2 = Noise();
			Motor(L, R, N1);
			Road(L, R, N1, N2);
			Sky(L, R, N1, N2);
			City(L, R, N1, N2);
			Events(L, R, N1);
			Music(L, R);
			*Out++ = Soft(L);
			*Out++ = Soft(R);
		}
	}

private:
	static constexpr float Tau = 6.2831853f;
	float Rate = 48000.f;
	uint32_t Seed = 22222;
	float sEngine = 0, sRpm = 900, sThrottle = 0, sSpeed = 0, sSkid = 0, sWet = 0, sRain = 0, sOpen = 1, sHum = 0, sTram = 0, sSiren = 0, sRotor = 0, sPan = 0, sRadio = 0;

	void Ease(float& Value, float Target, float PerSecond) { Value += (Target - Value) * (PerSecond / Rate); }
	float Noise()
	{
		Seed = Seed * 1664525u + 1013904223u;
		return float(int32_t(Seed)) / 2147483648.f;
	}
	float Random() { return 0.5f + 0.5f * Noise(); }
	static float Soft(float X) { return std::tanh(X * 1.1f) * 0.85f; }

	struct FLow // one pole low pass
	{
		float Y = 0.f;
		float Run(float X, float Hz, float InRate)
		{
			const float K = 1.f - std::exp(-Tau * Hz / InRate);
			return Y += (X - Y) * K;
		}
	};
	struct FBand // resonant band pass (state variable filter)
	{
		float Lo = 0.f, Bd = 0.f;
		float Run(float X, float Hz, float Q, float InRate)
		{
			const float F = 2.f * std::sin(3.14159265f * (Hz < InRate * 0.15f ? Hz : InRate * 0.15f) / InRate), D = 1.f / Q;
			Lo += F * Bd;
			const float Hi = X - Lo - D * Bd;
			Bd += F * Hi;
			return Bd * D;
		}
	};

	// ---- the car ----
	float Fire = 0.f;
	int32_t Cylinder = 0;
	FBand Exhaust1, Exhaust2, Squeal1, Squeal2;
	FLow EngineLow1, EngineLow2, RoadLow, SprayLow, WindLow;

	void Motor(float& L, float& R, float N)
	{
		if (sEngine < 0.002f)
		{
			return;
		}
		static const float Power[4] = {1.f, 0.84f, 0.95f, 0.79f}; // no engine is even
		Fire += sRpm / 30.f / Rate;                                // four cylinders: two explosions a turn
		if (Fire >= 1.f)
		{
			Fire -= 1.f;
			Cylinder = (Cylinder + 1) & 3;
		}
		const float Hz = sRpm / 30.f;
		const float Pulse = std::exp(-Fire * 5.f) * std::sin(Tau * Fire * 1.5f) * Power[Cylinder];
		const float Breath = N * std::exp(-Fire * 7.f) * (0.10f + 0.28f * sThrottle);
		float X = Pulse * (0.55f + 0.45f * sThrottle) + Breath;
		X += 0.9f * Exhaust1.Run(X, 95.f + Hz * 0.35f, 2.2f, Rate) + 0.7f * Exhaust2.Run(X, 260.f + Hz * 0.8f, 2.5f, Rate);
		X = std::tanh(X * (1.1f + 1.3f * sThrottle));
		const float Cut = 420.f + 1500.f * sThrottle + 0.16f * sRpm;
		X = EngineLow2.Run(EngineLow1.Run(X, Cut, Rate), Cut * 1.6f, Rate);
		const float Loud = sEngine * (0.17f + 0.15f * sThrottle + 0.000014f * sRpm);
		L += X * Loud;
		R += X * Loud;
	}

	void Road(float& L, float& R, float N1, float N2)
	{
		const float V = sSpeed < 45.f ? sSpeed / 45.f : 1.f;
		const float Rolling = RoadLow.Run(N1, 160.f + 500.f * V, Rate) * V * 0.75f;
		const float Wind = WindLow.Run(N2, 300.f + 900.f * V, Rate) * V * V * 0.55f;
		const float Spray = (N1 - SprayLow.Run(N1, 1800.f, Rate)) * V * sWet * 0.16f;
		const float Dry = 1.f - 0.75f * sWet;
		const float Cry = (Squeal1.Run(N1, 930.f + 260.f * V, 26.f, Rate) * 5.f + Squeal2.Run(N2, 1510.f + 300.f * V, 20.f, Rate) * 2.6f) * sSkid * Dry * 0.55f;
		const float Hiss = Rolling * sSkid * 0.8f;
		L += Rolling + Wind + Spray + Cry + Hiss;
		R += Rolling + Wind * 0.8f + Spray + Cry + Hiss;
	}

	// ---- rain, city ----
	FLow RainHighL, RainHighR, RoofL, RoofR, HumL, HumR, HumL2, HumR2, TramLow;
	float DropL = 0.f, DropR = 0.f, Swell = 0.f, SirenPhase = 0.f, SirenClock = 0.f, SirenHz = 740.f, TramPhase = 0.f, RotorPhase = 0.f;
	FLow RotorLow;
	float BirdLeft = 0.f, BirdPhase = 0.f, BirdBase = 3600.f, BirdPan = 0.f, BirdWait = 2.f;
	int32_t BirdNotes = 0;

	void Sky(float& L, float& R, float N1, float N2)
	{
		if (sRain < 0.002f)
		{
			return;
		}
		// under a roof the rain is far and dull
		const float A = N1 - RainHighL.Run(N1, 1300.f, Rate), B = N2 - RainHighR.Run(N2, 1300.f, Rate);
		if (Random() < 55.f * sRain / Rate) { DropL = 0.35f * Random(); }
		if (Random() < 55.f * sRain / Rate) { DropR = 0.35f * Random(); }
		DropL *= 1.f - 700.f / Rate;
		DropR *= 1.f - 700.f / Rate;
		const float Cut = 650.f + 7000.f * sOpen;
		L += RoofL.Run(A * 0.13f + N2 * DropL, Cut, Rate) * sRain * (0.55f + 0.45f * sOpen);
		R += RoofR.Run(B * 0.13f + N1 * DropR, Cut, Rate) * sRain * (0.55f + 0.45f * sOpen);
	}

	void City(float& L, float& R, float N1, float N2)
	{
		Swell += 0.07f / Rate;
		Swell -= Swell >= 1.f ? 1.f : 0.f;
		const float Loud = sHum * (0.8f + 0.2f * std::sin(Tau * Swell)) * 1.5f;
		L += HumL2.Run(HumL.Run(N1, 140.f, Rate), 260.f, Rate) * Loud;
		R += HumR2.Run(HumR.Run(N2, 140.f, Rate), 260.f, Rate) * Loud;
		if (sTram > 0.002f)
		{
			TramPhase += 47.f / Rate;
			TramPhase -= TramPhase >= 1.f ? 1.f : 0.f;
			const float Rumble = TramLow.Run(N1, 130.f, Rate) * 2.4f + 0.10f * std::sin(Tau * TramPhase) + 0.022f * std::sin(Tau * TramPhase * 9.f);
			L += Rumble * sTram * 0.5f;
			R += Rumble * sTram * 0.5f;
		}
		if (sSiren > 0.002f)
		{
			SirenClock += 1.7f / Rate;
			SirenClock -= SirenClock >= 2.f ? 2.f : 0.f;
			Ease(SirenHz, SirenClock < 1.f ? 988.f : 740.f, 90.f);
			SirenPhase += SirenHz / Rate;
			SirenPhase -= SirenPhase >= 1.f ? 1.f : 0.f;
			const float X = (std::sin(Tau * SirenPhase) + 0.33f * std::sin(Tau * SirenPhase * 3.f)) * sSiren * 0.13f;
			L += X * (1.f - 0.7f * (sPan > 0.f ? sPan : 0.f));
			R += X * (1.f + 0.7f * (sPan < 0.f ? sPan : 0.f));
		}
		if (sRotor > 0.002f)
		{
			// the blades: a dull blow 23 times a second, with the hiss of the air and the whine of the turbine
			RotorPhase += 23.3f / Rate;
			RotorPhase -= RotorPhase >= 1.f ? 1.f : 0.f;
			const float Blow = std::exp(-RotorPhase * 7.f);
			const float X = (std::sin(Tau * RotorPhase * 3.f) * Blow * 0.55f + RotorLow.Run(N1, 900.f, Rate) * (0.25f + Blow) * 0.9f) * sRotor * 0.5f;
			L += X;
			R += X;
		}
		// a bird now and then: a few quick falling notes
		const float Birds = In.Birds;
		if (BirdNotes > 0)
		{
			BirdLeft -= 1.f / Rate;
			const float Age = 1.f - BirdLeft / 0.11f;
			if (Age >= 0.f && Age < 1.f)
			{
				BirdPhase += (BirdBase * (1.18f - 0.3f * Age)) / Rate;
				BirdPhase -= BirdPhase >= 1.f ? 1.f : 0.f;
				const float X = std::sin(Tau * BirdPhase) * std::sin(3.14159265f * Age) * 0.035f * Birds;
				L += X * (1.f - BirdPan);
				R += X * BirdPan;
			}
			if (BirdLeft <= 0.f)
			{
				--BirdNotes;
				BirdLeft = 0.11f + 0.05f * Random();
				BirdBase *= 0.94f + 0.14f * Random();
			}
		}
		else if ((BirdWait -= 1.f / Rate) <= 0.f)
		{
			BirdWait = 1.5f + 7.f * Random();
			BirdNotes = 2 + int32_t(Random() * 5.f);
			BirdBase = 2900.f + 1700.f * Random();
			BirdPan = Random();
			BirdLeft = 0.11f;
		}
	}

	// ---- things that happen ----
	int32_t StepsDone = 0, BellsDone = 0;
	float StepLoud = 0.f, BumpLoud = 0.f, BumpRing = 0.f, BumpTime = 0.f, BellWait = 0.f, BellAge = 1000.f;
	FLow StepLow, BumpLow, ShotLow, EchoLow;
	float ShotLoud = 0.f, EchoLoud = 0.f, ShotTime = 0.f;

	void Events(float& L, float& R, float N)
	{
		if (In.Steps.load(std::memory_order_relaxed) != StepsDone)
		{
			StepsDone = In.Steps;
			StepLoud = 0.5f + 0.2f * Random();
		}
		StepLoud *= 1.f - 42.f / Rate;
		const float Step = StepLow.Run(N, 620.f + 900.f * sWet, Rate) * StepLoud;
		const float Hit = In.Bump.load(std::memory_order_relaxed);
		if (Hit > 0.f)
		{
			In.Bump = 0.f;
			BumpLoud = Hit < 1.f ? Hit : 1.f;
			BumpRing = BumpLoud;
			BumpTime = 0.f;
		}
		BumpLoud *= 1.f - 11.f / Rate;
		BumpRing *= 1.f - 16.f / Rate;
		BumpTime += 1.f / Rate;
		float Bump = 0.f;
		if (BumpLoud > 0.001f)
		{
			Bump = BumpLow.Run(N, 420.f, Rate) * BumpLoud * 2.4f + std::sin(Tau * 62.f * BumpTime) * BumpLoud * 0.5f +
				(std::sin(Tau * 731.f * BumpTime) + std::sin(Tau * 1187.f * BumpTime) + std::sin(Tau * 1973.f * BumpTime)) * BumpRing * 0.05f;
		}
		// a shot: a crack, a thump, and the street that gives it back
		const float Gun = In.Shot.load(std::memory_order_relaxed);
		if (Gun > 0.f)
		{
			In.Shot = 0.f;
			ShotLoud = Gun < 1.f ? Gun : 1.f;
			EchoLoud = ShotLoud;
			ShotTime = 0.f;
		}
		float Shot = 0.f;
		if (EchoLoud > 0.001f)
		{
			ShotLoud *= 1.f - 26.f / Rate;
			EchoLoud *= 1.f - 4.5f / Rate;
			ShotTime += 1.f / Rate;
			Shot = ShotLow.Run(N, 700.f + 6500.f * std::exp(-ShotTime * 40.f), Rate) * ShotLoud * 3.2f +
				std::sin(Tau * (52.f * ShotTime + 1.6f * (1.f - std::exp(-ShotTime * 30.f)))) * ShotLoud * 0.9f +
				EchoLow.Run(N, 480.f, Rate) * (ShotTime > 0.05f ? EchoLoud : 0.f) * 0.7f;
		}
		// the bells of the Santuario, one stroke after the other
		if (BellWait > 0.f)
		{
			BellWait -= 1.f / Rate;
		}
		else if (In.Bells.load(std::memory_order_relaxed) != BellsDone)
		{
			++BellsDone;
			BellWait = 2.1f;
			BellAge = 0.f;
		}
		float Bell = 0.f;
		if (BellAge < 9.f)
		{
			static const float Tone[7] = {0.5f, 1.f, 1.19f, 1.5f, 2.f, 2.67f, 3.4f}, Loud[7] = {0.7f, 0.8f, 0.5f, 0.3f, 0.45f, 0.18f, 0.1f};
			static const float Fade[7] = {0.45f, 0.7f, 1.f, 1.4f, 1.8f, 3.2f, 5.f};
			for (int32_t k = 0; k < 7; ++k)
			{
				Bell += std::sin(Tau * std::fmod(311.f * Tone[k] * BellAge, 1.f)) * Loud[k] * std::exp(-Fade[k] * BellAge);
			}
			Bell *= 0.045f * (BellAge < 0.004f ? BellAge / 0.004f : 1.f);
			BellAge += 1.f / Rate;
		}
		L += Step + Bump + Shot + Bell;
		R += Step + Bump + Shot + Bell * 0.85f;
	}

	// ---- the radio ----
	struct FVoice
	{
		int32_t Kind = 0; // 0 sine, 1 triangle, 2 saw, 3 square, 4 drum, 5 noise
		float Hz = 0.f, Phase = 0.f, Loud = 0.f, Attack = 0.005f, Length = 0.f, Age = 1.f, Cut = 0.f, Pan = 0.5f;
		FLow Low;
	};
	static constexpr int32_t NumVoices = 40;
	FVoice Voices[NumVoices];
	int32_t NextVoice = 0, StepIndex = 0, Station = 0;
	double StepTime = 0.0;
	FLow RadioBassL, RadioBassR;

	static float Note(int32_t Midi) { return 440.f * std::pow(2.f, float(Midi - 69) / 12.f); }
	void Play(int32_t Kind, float Hz, float Length, float Loud, float Cut, float Attack = 0.005f, float Pan = 0.5f)
	{
		FVoice& V = Voices[NextVoice];
		NextVoice = (NextVoice + 1) % NumVoices;
		V = FVoice();
		V.Kind = Kind;
		V.Hz = Hz;
		V.Loud = Loud;
		V.Length = Length > Attack + 0.02f ? Length : Attack + 0.02f;
		V.Attack = Attack;
		V.Cut = Cut;
		V.Pan = Pan;
		V.Age = 0.f;
		V.Phase = Kind == 4 ? 0.f : Random();
	}

	void Sixteenth(float S16)
	{
		const int32_t B = StepIndex % 16, Bar = (StepIndex / 16) % 4, Verse = (StepIndex / 64) % 4;
		if (Station == 1)
		{
			static const int32_t Chords[4][3] = {{45, 48, 52}, {41, 45, 48}, {48, 52, 55}, {43, 47, 50}};
			const int32_t* C = Chords[Bar];
			if (B % 4 == 0 && !(Verse == 3 && Bar == 3)) { Play(4, 0.f, 0.25f, 0.55f, 0.f); }
			if (B == 4 || B == 12) { Play(5, 1800.f, 0.18f, 0.20f, 0.f); }
			if (B % 4 == 2) { Play(5, 7000.f, 0.05f, 0.08f, 0.f); }
			if (B % 2 == 0) { Play(2, Note(C[0] - 12 + (B % 4 == 2 ? 12 : 0)), S16 * 1.8f, 0.13f, 700.f); }
			const int32_t Arp[4] = {C[0], C[1], C[2], C[0] + 12};
			if (Verse != 0) { Play(3, Note(Arp[B % 4] + 24), S16 * 0.9f, 0.03f, 2600.f, 0.005f, B % 2 ? 0.75f : 0.25f); }
			if (B == 0)
			{
				for (int32_t k = 0; k < 3; ++k)
				{
					Play(2, Note(C[k] + 12) * 1.004f, S16 * 16.f, 0.028f, 1400.f, 0.4f, 0.2f);
					Play(2, Note(C[k] + 12) * 0.996f, S16 * 16.f, 0.028f, 1400.f, 0.4f, 0.8f);
				}
			}
			if (Verse >= 2 && (B == 0 || B == 6 || B == 10 || (B == 14 && Bar % 2))) // a simple tune over the chords
			{
				static const int32_t Tune[4] = {76, 72, 79, 74};
				Play(1, Note(Tune[(Bar + B / 5) % 4]), S16 * 4.5f, 0.07f, 3200.f, 0.02f);
			}
		}
		else if (Station == 2)
		{
			static const int32_t Chords[4][4] = {{50, 53, 57, 60}, {55, 59, 62, 65}, {48, 52, 55, 59}, {57, 61, 64, 67}};
			const int32_t* C = Chords[Bar];
			if (B % 4 == 0) { Play(1, Note(C[B / 4] - 12), S16 * 3.6f, 0.20f, 800.f); }
			if (B == 0 || B == 6 || B == 10)
			{
				for (int32_t k = 0; k < 4; ++k) { Play(0, Note(C[k] + 12), S16 * 3.f, 0.05f, 3000.f, 0.01f, 0.25f + 0.15f * float(k)); }
			}
			if (B % 4 == 0) { Play(5, 6000.f, 0.12f, 0.045f, 0.f); }
			if (B == 4 || B == 12) { Play(5, 2500.f, 0.2f, 0.06f, 0.f); }
			if (Verse % 2 && (B == 2 || B == 8 || B == 11)) { Play(1, Note(C[(B + Bar) % 4] + 24), S16 * 2.5f, 0.05f, 2400.f, 0.02f); }
		}
	}

	void Music(float& L, float& R)
	{
		const int32_t Want = In.Radio.load(std::memory_order_relaxed);
		if (Want != Station && (Want == 0 ? sRadio < 0.01f : true))
		{
			Station = Want;
			StepIndex = 0;
			StepTime = 0.0;
			for (FVoice& V : Voices)
			{
				V.Age = V.Length + 1.f;
			}
		}
		if (Station == 0)
		{
			return;
		}
		const float S16 = 60.f / (Station == 1 ? 104.f : 86.f) / 4.f;
		StepTime -= 1.0 / double(Rate);
		if (StepTime <= 0.0)
		{
			StepTime += double(S16);
			Sixteenth(S16);
			StepIndex = (StepIndex + 1) % 256;
		}
		float A = 0.f, B = 0.f;
		for (FVoice& V : Voices)
		{
			if (V.Age >= V.Length)
			{
				continue;
			}
			const float Env = V.Age < V.Attack ? V.Age / V.Attack : std::exp(-6.f * (V.Age - V.Attack) / (V.Length - V.Attack));
			float X = 0.f, Hz = V.Hz;
			if (V.Kind == 4)
			{
				Hz = 45.f + 105.f * std::exp(-V.Age * 16.f);
			}
			if (V.Kind != 5)
			{
				V.Phase += Hz / Rate;
				V.Phase -= V.Phase >= 1.f ? 1.f : 0.f;
			}
			const float P = V.Phase, Dt = Hz / Rate;
			switch (V.Kind)
			{
			case 0: case 4: X = std::sin(Tau * P); break;
			case 1: X = 4.f * std::fabs(P - 0.5f) - 1.f; break;
			case 2: X = 2.f * P - 1.f - Blep(P, Dt); break;
			case 3: X = (P < 0.5f ? 1.f : -1.f) + Blep(P, Dt) - Blep(P < 0.5f ? P + 0.5f : P - 0.5f, Dt); break;
			default: { const float N = Noise(); X = N - V.Low.Run(N, V.Hz, Rate); }
			}
			if (V.Cut > 0.f)
			{
				X = V.Low.Run(X, V.Cut, Rate);
			}
			X *= Env * V.Loud;
			A += X * (1.f - V.Pan);
			B += X * V.Pan;
			V.Age += 1.f / Rate;
		}
		// small loudspeakers: no deep bass
		A -= RadioBassL.Run(A, 70.f, Rate);
		B -= RadioBassR.Run(B, 70.f, Rate);
		L += A * 0.75f * sRadio;
		R += B * 0.75f * sRadio;
	}

	static float Blep(float P, float Dt) // rounds the corners of saw and square: no false tones
	{
		if (P < Dt)
		{
			const float T = P / Dt;
			return T + T - T * T - 1.f;
		}
		if (P > 1.f - Dt)
		{
			const float T = (P - 1.f) / Dt;
			return T * T + T + T + 1.f;
		}
		return 0.f;
	}
};
