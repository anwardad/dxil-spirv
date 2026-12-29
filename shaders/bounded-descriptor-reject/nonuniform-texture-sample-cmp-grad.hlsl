float main(float2 uv : TEXCOORD0, nointerpolation uint descriptor_index : TEXCOORD1) : SV_Target
{
    Texture2D<float> texture = ResourceDescriptorHeap[NonUniformResourceIndex(descriptor_index)];
    SamplerComparisonState sampler = SamplerDescriptorHeap[0];
    return texture.SampleCmpGrad(sampler, uv, 0.5, float2(0.01, 0.0), float2(0.0, 0.01));
}
