/* Daily features matching features.py. p is a chronological window of
   60 positive closes. Pass four levels and storage for nine outputs. */
#include <math.h>

#ifdef _WIN32
__declspec(dllexport)
#endif
void calculate_features(const double p[60], const double q[4], double width, double out[9])
{
    int hi = 0, lo = 0;
    for (int i = 1; i < 60; i++) {
        if (p[i] >= p[hi]) hi = i;
        if (p[i] <= p[lo]) lo = i;
    }
    if (p[hi] == p[lo]) {
        for (int i = 0; i < 9; ++i) out[i] = 0;
        return;
    }
    double avg = 0, variance = 0;
    for (int i = 40; i < 60; ++i) avg += p[i]/p[i-1] - 1;
    avg /= 20;
    for (int i = 40; i < 60; ++i) {
        double x = (p[i]/p[i-1] - 1) - avg;
        variance += x*x;
    }
    const int sign = hi > lo ? 1 : -1;
    const double position = (p[59]-p[lo]) / (p[hi]-p[lo]);
    const double depth = sign == 1 ? 1-position : position;
    out[0] = p[59]/p[54] - 1;
    out[1] = p[59]/p[39] - 1;
    out[2] = sqrt(variance/20);
    out[3] = 2*position - 1;
    out[4] = sign;
    for (int i = 0; i < 4; ++i)
        out[5+i] = sign * fmax(0.0, 1 - fabs(depth-q[i]) / width);
}
