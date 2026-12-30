float main(float2 uv : TEXCOORD0, nointerpolation uint texture_index : TEXCOORD1, nointerpolation uint sampler_index : TEXCOORD2) : SV_Target
{
    Texture2D<float> texture = ResourceDescriptorHeap[NonUniformResourceIndex(texture_index)];
    SamplerComparisonState sampler = SamplerDescriptorHeap[NonUniformResourceIndex(sampler_index)];
    return texture.SampleCmpGrad(sampler, uv, 0.5, float2(0.01, 0.0), float2(0.0, 0.01));
}
