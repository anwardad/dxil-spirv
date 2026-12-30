float main(float4 position : SV_Position, nointerpolation uint descriptor_index : TEXCOORD0) : SV_Target0
{
    Texture2D<float4> texture = ResourceDescriptorHeap[NonUniformResourceIndex(descriptor_index)];
    SamplerState sampler = SamplerDescriptorHeap[NonUniformResourceIndex(descriptor_index)];
    return texture.CalculateLevelOfDetail(sampler, position.xy);
}
