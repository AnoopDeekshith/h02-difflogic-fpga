// Float32 bilinear gate evaluation. Rows are gates, columns are examples.
// q contains the four expected truth-table entries in 00,01,10,11 order.
#include <cstdint>

extern "C" void forward_gates(int width, int batch, const int64_t* ia, const int64_t* ib,
                              const float* x, const float* q, float* out) {
    for (int g = 0; g < width; ++g) {
        const float* a = x + ia[g] * batch;
        const float* b = x + ib[g] * batch;
        const float c = q[4*g];
        const float u = q[4*g+2] - c;
        const float v = q[4*g+1] - c;
        const float w = q[4*g+3] - q[4*g+2] - q[4*g+1] + c;
        float* y = out + g * batch;
        for (int j = 0; j < batch; ++j)
            y[j] = c + a[j]*u + b[j]*v + a[j]*b[j]*w;
    }
}

extern "C" void backward_gates(int width, int batch, const int64_t* ia, const int64_t* ib,
                               const float* x, const float* q, const float* dy,
                               float* dx, float* dq) {
    for (int g = 0; g < width; ++g) {
        const float* a = x + ia[g] * batch;
        const float* b = x + ib[g] * batch;
        const float* d = dy + g * batch;
        const float c = q[4*g];
        const float u = q[4*g+2] - c;
        const float v = q[4*g+1] - c;
        const float w = q[4*g+3] - q[4*g+2] - q[4*g+1] + c;
        float s00 = 0, s01 = 0, s10 = 0, s11 = 0;
        for (int j = 0; j < batch; ++j) {
            const float da = d[j] * a[j];
            const float db = d[j] * b[j];
            s00 += (d[j] - da) * (1 - b[j]);
            s01 += db - db * a[j];
            s10 += da - da * b[j];
            s11 += da * b[j];
        }
        dq[4*g] = s00;
        dq[4*g+1] = s01;
        dq[4*g+2] = s10;
        dq[4*g+3] = s11;
        if (!dx) continue;
        // A gate may use the same input twice, so accumulate separately.
        float* grad_a = dx + ia[g] * batch;
        float* grad_b = dx + ib[g] * batch;
        for (int j = 0; j < batch; ++j)
            grad_a[j] += d[j] * (u + b[j]*w);
        for (int j = 0; j < batch; ++j)
            grad_b[j] += d[j] * (v + a[j]*w);
    }
}
