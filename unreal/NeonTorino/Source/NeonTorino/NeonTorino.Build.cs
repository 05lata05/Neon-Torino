// Copyright Epic Games, Inc. All Rights Reserved.

using UnrealBuildTool;

public class NeonTorino : ModuleRules
{
	public NeonTorino(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		// every .cpp on its own: files may use the same names inside, and a change in one compiles only that one
		bUseUnity = false;

		PublicDependencyModuleNames.AddRange(new string[] {
			"Core",
			"CoreUObject",
			"Engine",
			"InputCore",
			"EnhancedInput",
			"ChaosVehicles",
			"PhysicsCore",
			"ProceduralMeshComponent",
			"UMG",
			"Slate",
			"Json",
			"AssetRegistry",
			"AudioMixer"
		});

		PublicIncludePaths.AddRange(new string[] {
			"NeonTorino",
			"NeonTorino/SportsCar",
			"NeonTorino/OffroadCar",
			"NeonTorino/Variant_OffRoad",
			"NeonTorino/Variant_TimeTrial",
			"NeonTorino/Variant_TimeTrial/UI",
			"NeonTorino/Transit",
			"NeonTorino/City",
			"NeonTorino/Player"
		});

		PrivateDependencyModuleNames.AddRange(new string[] { });

		// Uncomment if you are using Slate UI
		// PrivateDependencyModuleNames.AddRange(new string[] { "Slate", "SlateCore" });

		// Uncomment if you are using online features
		// PrivateDependencyModuleNames.Add("OnlineSubsystem");

		// To include OnlineSubsystemSteam, add it to the plugins section in your uproject file with the Enabled attribute set to true
	}
}
