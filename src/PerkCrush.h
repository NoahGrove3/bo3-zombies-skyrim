// written by tools/perkstones.py: every perk's colour (sheets/perks.json, in its order) and the threads that leave the crushed rune (tools/perkcrush.py)
#pragma once
namespace crush
{
	inline constexpr std::uint32_t kRgb[] = { 0xD02020, 0x7AA8FF, 0x8FE0FF, 0xB060FF, 0xA8B4C4, 0xFFD24A, 0x58D070, 0x9A6BFF, 0x7A4BDF, 0xD8D0C0, 0xFF8A30, 0xFF5A20, 0x4A8BFF, 0x7CFF3C, 0xA0D040, 0xD03A50, 0xB4C8FF, 0x6878C8, 0xD8E0F0, 0x6EC8FF };
	struct Strand { float at, secs; int path; float roll, wide, light; };
	inline constexpr Strand kStrands[] = {
		{ 0.087f, 0.816f, 0, 2.318f, 0.775f, 0.994f },
		{ 0.196f, 0.909f, 1, 2.072f, 0.958f, 0.605f },
		{ 0.256f, 0.958f, 2, 0.056f, 1.137f, 0.922f },
		{ 0.378f, 0.733f, 3, 1.303f, 1.060f, 0.745f },
		{ 0.453f, 0.754f, 4, 1.170f, 0.848f, 0.892f },
		{ 0.529f, 0.750f, 0, 5.440f, 0.634f, 0.748f },
		{ 0.610f, 0.809f, 1, 2.625f, 1.082f, 0.754f },
		{ 0.686f, 0.992f, 2, 1.733f, 1.087f, 0.713f },
		{ 0.751f, 0.967f, 3, 0.411f, 1.070f, 0.922f },
		{ 0.855f, 0.737f, 4, 1.500f, 1.015f, 0.747f },
		{ 0.885f, 0.914f, 0, 5.023f, 1.134f, 0.618f },
		{ 0.972f, 0.956f, 1, 0.577f, 0.715f, 0.753f },
		{ 1.053f, 0.872f, 2, 5.455f, 0.929f, 0.844f },
		{ 1.135f, 0.779f, 3, 2.824f, 1.143f, 0.959f },
		{ 1.215f, 0.869f, 4, 5.456f, 0.929f, 0.729f },
		{ 1.275f, 0.776f, 0, 3.597f, 0.738f, 0.902f },
		{ 1.361f, 0.998f, 1, 5.244f, 0.586f, 0.876f },
		{ 1.431f, 0.964f, 2, 3.088f, 0.836f, 0.789f },
		{ 1.468f, 0.988f, 3, 6.198f, 0.708f, 0.981f },
		{ 1.541f, 0.744f, 4, 4.598f, 1.040f, 0.640f },
		{ 1.648f, 0.832f, 0, 1.167f, 0.730f, 0.601f },
		{ 1.708f, 0.800f, 1, 4.354f, 0.827f, 0.606f },
		{ 1.767f, 0.991f, 2, 1.161f, 1.128f, 0.603f },
		{ 1.835f, 0.769f, 3, 6.255f, 0.880f, 0.942f },
		{ 1.910f, 0.846f, 4, 1.630f, 1.073f, 0.948f },
		{ 1.982f, 0.946f, 0, 0.262f, 0.681f, 0.800f },
	};
}
