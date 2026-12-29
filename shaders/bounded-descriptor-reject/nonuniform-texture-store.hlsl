void main(float4 position : SV_Position, nointerpolation uint descriptor_index : TEXCOORD0)
{
    RWTexture2D<float4> texture = ResourceDescriptorHeap[NonUniformResourceIndex(descriptor_index)];
    texture[int2(position.xy)] = float4(0.25, 0.5, 0.75, 1.0);
}
