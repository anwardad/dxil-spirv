float4 main(float2 uv : TEXCOORD0, nointerpolation uint descriptor_index : TEXCOORD1) : SV_Target
{
    Texture2D<float> texture = ResourceDescriptorHeap[0];
    SamplerComparisonState sampler = SamplerDescriptorHeap[NonUniformResourceIndex(descriptor_index)];
    return texture.GatherCmp(sampler, uv, 0.5);
}
