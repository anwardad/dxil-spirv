Texture2D<float4> main_texture = ResourceDescriptorHeap[0];
SamplerState main_sampler = SamplerDescriptorHeap[0];

float4 main(float2 uv : TEXCOORD0, nointerpolation uint descriptor_index : TEXCOORD1) : SV_Target
{
    Texture2D<float4> texture = ResourceDescriptorHeap[NonUniformResourceIndex(descriptor_index)];
    return texture.Sample(main_sampler, uv);
}
